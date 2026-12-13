import {decodeFleetAudio} from '../fleet-assets.mjs';
import {exhibitGunSound} from './report_sound.js';
import {airborneSound} from './propeller.js';

// Independent soundtrack stems follow the viewer's clock, including scrubs and camera changes.
export function fleetSound(library, seaButton, musicButton) {
  let context,air,airLoading,report;
  const Audio = window.AudioContext || window.webkitAudioContext;
  const available = key => Boolean(Audio && library && Object.hasOwn(library,key));
  const state = {time: 0, active: false, ship: '', speaking: false};
  const tracks = [
    {key: 'sea', label: '环境声', button: seaButton, enabled: available('sea')},
    {key: 'music', label: '配乐', button: musicButton, enabled: available('music')}
  ];
  const seconds = library?.seconds || 54;
  const phase = time => ((time % seconds) + seconds) % seconds;

  function label(track) {
    if (!track.button) return;
    const caption = (track.enabled ? '关闭' : '开启') + track.label;
    track.button.textContent = caption;
    track.button.setAttribute('aria-pressed', String(track.enabled));
    track.button.title = caption;
  }

  function stop(track) {
    if (!track.source) return;
    track.source.stop();
    track.source.disconnect();
    track.source = null;
  }

  function sync(track) {
    if (!track.enabled || !state.active || document.hidden || !track.buffer || context?.state !== 'running') {
      stop(track);
      return;
    }
    const now = context.currentTime;
    const position = phase(state.time);
    if (track.source) {
      const heard = phase(track.offset + now - track.started);
      const error = Math.abs(heard - position);
      if (Math.min(error, seconds - error) > .34) stop(track);
    }
    if (!track.source) {
      const source = context.createBufferSource();
      source.buffer = track.buffer;
      source.loop = true;
      source.loopStart = 0;
      source.loopEnd = Math.min(seconds, track.buffer.duration);
      source.connect(track.filter || track.gain);
      source.start(0, position);
      track.source = source;
      track.started = now;
      track.offset = position;
    }
    const target = track.key === 'sea'
      ? (state.speaking ? .38 : .59)
      : (state.speaking ? .35 : .76);
    if (target !== track.level) {
      track.gain.gain.setTargetAtTime(target, now, state.speaking ? .045 : .28);
      track.level = target;
    }
    if (track.filter) {
      const cutoff = state.ship === 'sub' ? 710 : 10500;
      if (track.cutoff !== cutoff) {
        track.filter.frequency.setTargetAtTime(cutoff, now, .28);
        track.cutoff = cutoff;
      }
    }
  }

  async function decode(key) {
    return decodeFleetAudio(context, library[key]);
  }

  function unlock() {
    if (!tracks.some(track => track.enabled)) return;
    try {
      if (!context) {
        context = new Audio();
        context.onstatechange = () => tracks.forEach(sync);
      }
      // Resume synchronously within the user's gesture; decoding may take longer.
      if (context.state !== 'running') context.resume().catch(() => {});
    } catch { return; }
    if (tracks[0].enabled && library.propeller && !airLoading) {
      airLoading = decode('propeller').then(buffer => { air = airborneSound(context, buffer); })
        .catch(() => { airLoading = null; });
    }
    for (const track of tracks) if (track.enabled) load(track);
  }

  function stopReports() { report?.stop(); }

  function gunReport(size, distance, pan) {
    if (!tracks[0].enabled || document.hidden) return;
    unlock();
    if (!context) return;
    report ??= exhibitGunSound(context);
    report.play(size,distance,pan);
  }

  function waterSplash(distance,pan) {
    if (tracks[0].enabled && !document.hidden && context?.state==='running') report?.splash(distance,pan);
  }

  async function load(track) {
    if (track.buffer || track.pending) return;
    try {
      if (!track.gain) {
        track.gain = context.createGain();
        track.gain.gain.value = 0;
        track.gain.connect(context.destination);
        if (track.key === 'sea') {
          track.filter = context.createBiquadFilter();
          track.filter.type = 'lowpass';
          track.filter.Q.value = .61;
          track.filter.connect(track.gain);
        }
      }
      track.pending = decode(track.key);
      track.buffer = await track.pending;
      sync(track);
    } catch {
      track.enabled = false;
      label(track);
      stop(track);
    } finally {
      track.pending = null;
    }
  }

  for (const track of tracks) {
    if (!track.button) continue;
    label(track);
    track.button.disabled = !available(track.key);
    track.button.addEventListener('click', () => {
      track.enabled = !track.enabled;
      label(track);
      if (track.enabled) { unlock(); sync(track); }
      else { stop(track); if (track.key === 'sea') {air?.stop();stopReports();} }
    });
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {tracks.forEach(stop);air?.stop();stopReports();}
  });
  window.addEventListener('pagehide', () => {tracks.forEach(stop);air?.stop();stopReports();});
  return {
    unlock, gunReport, waterSplash, stopReports,
    tick(time, active, ship = state.ship, speaking = false, planes=[], camera=null) {
      state.time = Number.isFinite(time) ? time : 0;
      state.active = Boolean(active);
      state.ship = ship;
      state.speaking = speaking;
      tracks.forEach(sync);
      if(air&&tracks[0].enabled&&active&&!document.hidden)air.update(planes,camera,speaking,state.time);
      else air?.stop();
    }
  };
}

