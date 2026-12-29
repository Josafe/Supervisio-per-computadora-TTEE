// Passa el so del micròfon a la pàgina, a trossos petits i sense tocar-lo (RF-48). Funciona en un fil a part.
class Orella extends AudioWorkletProcessor {
  constructor() {
    super()
    this.ple = new Float32Array(4096)
    this.n = 0
  }

  process([entrada]) {
    const so = entrada[0] // un sol canal: s'ha demanat així
    if (so) for (const mostra of so) {
      this.ple[this.n++] = mostra
      if (this.n === this.ple.length) {
        this.port.postMessage(this.ple, [this.ple.buffer])
        this.ple = new Float32Array(4096)
        this.n = 0
      }
    }
    return true
  }
}
registerProcessor('orella', Orella)
