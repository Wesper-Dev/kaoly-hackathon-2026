const PERIODE_MS = 100

/** Ouvre le micro et donne son niveau, de 0 à 1. La fonction rendue referme tout. */
export async function mesurerMicro(surNiveau: (niveau: number) => void): Promise<() => void> {
  const flux = await navigator.mediaDevices.getUserMedia({ audio: true })
  const contexte = new AudioContext()
  const analyseur = contexte.createAnalyser()
  contexte.createMediaStreamSource(flux).connect(analyseur)
  void contexte.resume()
  const onde = new Float32Array(analyseur.fftSize)
  const minuteur = setInterval(() => {
    analyseur.getFloatTimeDomainData(onde)
    surNiveau(Math.sqrt(onde.reduce((somme, v) => somme + v * v, 0) / onde.length))
  }, PERIODE_MS)
  return () => {
    clearInterval(minuteur)
    flux.getTracks().forEach((piste) => piste.stop())
    void contexte.close()
  }
}
