import { expect, type APIRequestContext } from '@playwright/test'

/** Un serveur public protège cette route par un jeton ; il ne part que dans cette requête. */
export async function remettreAZero(request: APIRequestContext) {
  const jeton = process.env.RELAIS_RESET_JETON
  const reponse = await request.post('/api/demo/reset', { headers: jeton ? { 'X-Relais-Reset': jeton } : {} })
  expect(reponse.ok(), 'remise à zéro : ' + reponse.status()).toBeTruthy()
}
