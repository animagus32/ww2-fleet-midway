// Render the original orchestration using the installed macOS General MIDI sound bank.
// swiftc render_score.swift -o render_score && render_score score.json output.caf
import Foundation
import AVFoundation
import AudioToolbox

struct Instrument: Decodable { let patch: UInt8; let drums: Bool; let gain: Float; let pan: Float }
struct Note: Decodable { let at: Double; let duration: Double; let part: Int; let pitch: UInt8; let velocity: UInt8 }
struct Piece: Decodable { let seconds: Double; let instruments: [Instrument]; let notes: [Note] }
struct Edge { let frame: Int; let part: Int; let pitch: UInt8; let velocity: UInt8 }

let args = CommandLine.arguments
guard args.count == 3 else { fatalError("usage: render_score score.json output.caf") }
let piece = try JSONDecoder().decode(Piece.self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
let engine = AVAudioEngine()
let format = AVAudioFormat(standardFormatWithSampleRate: 48000, channels: 2)!
let samplerBank = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
let hall = AVAudioUnitReverb()
hall.loadFactoryPreset(.mediumHall)
hall.wetDryMix = 13
let ensemble = AVAudioMixerNode()
engine.attach(ensemble)
engine.attach(hall)
engine.connect(ensemble, to: hall, format: format)
engine.connect(hall, to: engine.mainMixerNode, format: format)
var instruments = [AVAudioUnitSampler]()
for part in piece.instruments {
    let unit = AVAudioUnitSampler()
    engine.attach(unit)
    engine.connect(unit, to: ensemble, format: format)
    try unit.loadSoundBankInstrument(at: samplerBank, program: part.patch,
                                     bankMSB: UInt8(part.drums ? kAUSampler_DefaultPercussionBankMSB : kAUSampler_DefaultMelodicBankMSB),
                                     bankLSB: UInt8(kAUSampler_DefaultBankLSB))
    unit.volume = part.gain
    unit.pan = part.pan
    instruments.append(unit)
}
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: 2048)
try engine.start()
let file = try AVAudioFile(forWriting: URL(fileURLWithPath: args[2]), settings: format.settings)
let buffer = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 2048)!
let end = Int((piece.seconds * 48000).rounded())
var edges = [Edge]()
for n in piece.notes {
    let onset = max(0, Int((n.at * 48000.0).rounded()))
    let release = max(onset + 1, Int(((n.at + n.duration) * 48000.0).rounded()))
    edges.append(Edge(frame:onset, part:n.part, pitch:n.pitch, velocity:n.velocity))
    edges.append(Edge(frame:release, part:n.part, pitch:n.pitch, velocity:0))
}
edges.sort { a,b in a.frame == b.frame ? a.velocity < b.velocity : a.frame < b.frame }
var index = 0
while Int(engine.manualRenderingSampleTime) < end {
    let now = Int(engine.manualRenderingSampleTime)
    while index < edges.count && edges[index].frame <= now {
        let e = edges[index]
        if e.velocity == 0 { instruments[e.part].stopNote(e.pitch, onChannel: 0) }
        else { instruments[e.part].startNote(e.pitch, withVelocity: e.velocity, onChannel: 0) }
        index += 1
    }
    let next = min(end,index < edges.count ? edges[index].frame : end)
    let count = AVAudioFrameCount(min(2048,next-now))
    guard count > 0 else { continue }
    let status = try engine.renderOffline(count, to: buffer)
    if status == .success { try file.write(from: buffer) }
    else if status != AVAudioEngineManualRenderingStatus.cannotDoInCurrentContext { fatalError("Manual audio rendering failed, status \(status.rawValue)") }
}
engine.stop()

