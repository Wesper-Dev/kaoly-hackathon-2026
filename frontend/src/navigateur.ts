import { t } from './langue.ts'

const { userAgent, platform, maxTouchPoints } = navigator

/** Un iPad récent se présente comme un Mac, mais il est tactile. */
export const estIOS = /iPhone|iPad|iPod/.test(userAgent) || (platform === 'MacIntel' && maxTouchPoints > 1)
export const estAndroid = /Android/i.test(userAgent)
export const estChromiumDeBureau = /Chrom(e|ium)/.test(userAgent) && !estAndroid && !estIOS

const INTEGRES: [RegExp, string][] = [
  [/Instagram/, 'Instagram'],
  [/FBAN|FBAV/, 'Facebook'],
  [/LinkedInApp/, 'LinkedIn'],
  [/; wv\)/, t('une application Android', 'an Android app')],
]
const AUTRES: [RegExp, string][] = [
  [/Firefox|FxiOS/, 'Firefox'],
  [/Edg/, 'Edge'],
  [/CriOS|Chrome/, 'Chrome'],
  [/Safari/, 'Safari'],
]

const reconnaitre = (liste: [RegExp, string][]) => liste.find(([motif]) => motif.test(userAgent))?.[1]

const application = reconnaitre(INTEGRES)
export const navigateurIntegre = application !== undefined
export const nomNavigateur = application ? t(`navigateur intégré à ${application}`, `the browser built into ${application}`) : reconnaitre(AUTRES) ?? t('inconnu', 'unknown')
