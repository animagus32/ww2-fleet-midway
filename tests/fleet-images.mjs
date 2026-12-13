export function mockImages(t) {
  // The GLTF loader only needs image dimensions when reading the embedded aircraft and carrier textures in Node.
  class Image {
    set src(_) { this.height=1; queueMicrotask(()=>this.onload?.()); }
  }
  const globals = {self:globalThis, Image, createImageBitmap:async () => ({width:1,height:1,close(){}})};
  for (const [name,value] of Object.entries(globals)) {
    const previous = Object.getOwnPropertyDescriptor(globalThis,name);
    Object.defineProperty(globalThis,name,{configurable:true,value});
    t.after(() => previous ? Object.defineProperty(globalThis,name,previous) : delete globalThis[name]);
  }
}
