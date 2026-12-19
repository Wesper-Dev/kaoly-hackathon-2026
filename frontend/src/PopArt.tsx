import { useId } from 'react'
import './pop-art.css'

const bleu = 'var(--pop-bleu)'
const rouge = 'var(--pop-rouge)'
const jaune = 'var(--pop-jaune)'
const noir = 'var(--pop-noir)'
const blanc = 'var(--pop-blanc)'

/** Deux points par maille, décalés d'une demi-période comme sur une planche imprimée. */
function Points({ id, couleur, rayon }: { id: string; couleur: string; rayon: number }) {
  return (
    <pattern id={id} width="6" height="6" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r={rayon} fill={couleur} />
      <circle cx="4.5" cy="4.5" r={rayon} fill={couleur} />
    </pattern>
  )
}

export function Trame() {
  const id = useId()
  return (
    <svg className="relais-trame" aria-hidden="true" focusable="false">
      <defs><Points id={id} couleur={bleu} rayon={0.9} /></defs>
      <rect width="100%" height="12" fill={'url(#' + id + ')'} />
      <path d="M0 0H43L37 12H0Z" fill={bleu} />
      <path d="M43 0H75L69 12H37Z" fill={jaune} />
      <path d="M75 0H91L85 12H69Z" fill={rouge} />
    </svg>
  )
}

/** Le froid commercial, la clé à fourche et le technicien en bleu de travail. */
function Intervention() {
  const id = useId()
  const trame = 'url(#' + id + ')'
  const ombre = 'url(#' + id + '-ombre)'
  return (
    <svg viewBox="0 0 400 260" aria-hidden="true" focusable="false">
      <defs>
        <Points id={id} couleur={rouge} rayon={0.92} />
        <Points id={id + '-ombre'} couleur={noir} rayon={1.3} />
      </defs>
      <path fill={jaune} d="M0 0H400V260H0Z" />
      <path fill={trame} d="M0 0H400V260H0Z" />
      <path fill={jaune} d="M403 72L128 193 361 0H302L128 193 403 119Z" />
      {/* Vitrine réfrigérée en perspective. */}
      <g stroke={noir} strokeWidth="4">
        <path fill={blanc} d="M-9 101L106 114Q149 122 156 206L161 272H-9Z" />
        <path fill={bleu} d="M-8 113L98 124Q129 132 134 194L-8 185Z" />
        <path fill="none" d="M-8 198L146 205 156 200M-8 214L145 220M146 205L150 266" />
        <path fill={noir} strokeWidth="2" d="M-5 225L102 231V255L-5 250Z" />
        <path stroke={blanc} strokeWidth="2" d="M-6 233L94 238M-6 240L94 245" />
        <path fill={blanc} stroke="none" d="M-5 123L31 117 0 168ZM87 125L99 128 63 189 48 188ZM105 132L110 136 77 191 72 191Z" />
        <g transform="translate(39 152)" fill="none" stroke={blanc} strokeWidth="3.5">
          <path d="M0-21V21M-18-10L18 10M-18 10L18-10" />
          <path d="M-6-16L0-10 6-16M-6 16L0 10 6 16M-17-2L-10-6-11-14M17-2L10-6 11-14M-17 2L-10 6-11 14M17 2L10 6 11 14" />
        </g>
      </g>
      {/* Épaules, col et nuque. */}
      <g stroke={noir} strokeWidth="4.5">
        <path fill={bleu} d="M173 278Q188 234 242 222L271 202 325 177 362 186 409 217V282Z" />
        <path fill={blanc} d="M277 167L344 146 341 202 296 267 270 228Z" />
        <path fill={trame} stroke="none" d="M282 180L344 164 331 220 296 248 273 225Z" />
        <path fill={noir} d="M277 195L326 169 288 226 277 226Z" />
        <path fill={bleu} d="M253 210L268 193 278 229 296 268 250 235 231 246ZM309 262L350 177 373 190 376 236 352 229Z" />
        <path fill={ombre} stroke="none" d="M352 230L374 239 370 196 407 222 408 267H324Z" />
        <path fill={noir} stroke="none" d="M332 261L379 239 363 254 378 254 370 266ZM190 245L231 231 201 262H178Z" />
      </g>
      {/* Visage en trois quarts. */}
      <path fill={noir} d="M243 96Q236 37 324 50 391 54 363 138L371 131 359 156 366 153Q364 178 339 184L318 162Z" />
      <path fill={blanc} stroke={noir} strokeWidth="4.4" d="M236 86Q229 110 236 124L226 145Q222 153 240 154L243 171Q249 182 254 198Q259 211 277 207L308 194Q323 184 329 164Q353 165 354 140Q352 117 332 131L324 87Z" />
      <path fill={trame} d="M236 97L329 92 332 136 347 130 347 151 326 160 311 187 268 204 253 185 281 183 295 167 291 141 277 128 285 105 239 114Z" />
      <path fill={noir} d="M315 99Q307 120 318 127L322 150 333 128 338 95ZM235 113Q244 105 254 114L251 119 236 117ZM260 112Q277 99 296 108L303 116Q279 108 263 118Z" />
      <path fill={blanc} stroke={noir} strokeWidth="2.5" d="M264 127Q274 114 291 123Q282 134 264 127ZM236 126Q241 118 250 124Q247 132 236 126Z" />
      <path fill="none" stroke={noir} strokeWidth="2.7" d="M255 123L241 145 252 148M266 136Q278 137 285 133M331 143Q340 128 346 138L341 150M262 190L275 189" />
      <path fill={noir} d="M333 151L337 142 341 143 337 150ZM233 151L243 153 242 156Z" />
      <circle cx="273" cy="125" r="5" /><circle cx="243" cy="125" r="4" />
      <path fill={noir} d="M242 163Q266 168 292 151Q284 182 261 181Q249 175 242 163Z" />
      <path fill={blanc} d="M249 166Q270 166 286 157L279 167Q264 174 253 171Z" />
      <path fill={rouge} d="M260 177L278 172Q271 180 260 177Z" />
      <path fill="none" stroke={noir} strokeWidth="2" d="M253 181L256 184M266 196L268 199M278 195L280 198M289 190L291 194M298 185L300 189M306 178L309 181M291 147L300 153" />
      {/* Casquette et visière. */}
      <path fill={bleu} stroke={noir} strokeWidth="5" d="M227 89Q234 29 288 28Q351 22 367 82L365 109 327 100Z" />
      <path fill={ombre} d="M297 32Q328 46 323 89L365 103Q365 40 297 32Z" />
      <path fill="none" stroke={noir} strokeWidth="3" d="M282 30Q314 33 314 91M277 27L279 23 292 24 294 29" />
      <path fill={blanc} d="M249 62L280 45 284 54 252 71Z" />
      <path fill={noir} d="M211 93L296 87 336 102Q285 96 233 111Z" />
      <path fill={bleu} stroke={noir} strokeWidth="4" d="M218 96Q188 99 189 90Q201 73 254 78Q295 78 324 96Q279 86 218 96Z" />
      {/* Main et outil, détachés de la vitrine. */}
      <g transform="rotate(-25 167 163)" stroke={noir} strokeWidth="4.5">
        <path fill={blanc} d="M144 116L145 139 162 150 178 141 179 116Q203 136 185 157L175 165 177 260H151L153 165Q121 151 144 116Z" />
        <path fill={noir} stroke="none" d="M137 142Q149 162 164 157L161 172 154 173 154 162Q138 155 137 142ZM162 174L167 171V230H162Z" />
      </g>
      <path fill={blanc} stroke={noir} strokeWidth="4" d="M156 260L132 224Q127 215 134 207Q131 197 141 193Q146 186 153 187L174 183Q189 181 192 195L209 222Q222 241 220 266Z" />
      <path fill={trame} d="M138 210L169 201 197 219 218 252 164 270Z" />
      <path fill={blanc} stroke={noir} strokeWidth="4" d="M142 193L170 188Q183 189 180 199Q198 197 197 210Q208 218 197 225L171 239Q159 244 154 232Q142 233 141 223Q129 220 134 207M133 207L167 197M141 223L180 200M154 232L193 211" />
      <path fill={bleu} stroke={noir} strokeWidth="4.5" d="M153 264L221 229 245 267Z" />
      <path stroke={noir} strokeWidth="3" fill="none" d="M116 130L102 122M124 117L118 103M181 112L192 101M189 125L203 120" />
      {/* Bulle. */}
      <path fill={blanc} stroke={noir} strokeWidth="4" d="M165 87Q193 109 215 132Q200 107 194 82C230 70 231 32 199 20C151 2 58 7 28 25C3 40 3 72 33 84Q85 104 165 87Z" />
      <text x="116" y="46" fontSize="22">J'ai changé le</text>
      <text x="116" y="72" fontSize="23" textLength="168" lengthAdjust="spacingAndGlyphs">compresseur !</text>
    </svg>
  )
}

/** Le regard de la comptable suit la facture qui s'échappe. */
function Facturation() {
  const id = useId()
  const trame = 'url(#' + id + ')'
  const peau = 'url(#' + id + '-peau)'
  return (
    <svg viewBox="0 0 400 260" aria-hidden="true" focusable="false">
      <defs>
        <Points id={id} couleur={noir} rayon={1.18} />
        <Points id={id + '-peau'} couleur={rouge} rayon={1.02} />
      </defs>
      <path fill={rouge} d="M0 0H400V260H0Z" />
      <path fill={trame} d="M0 0H139L302 169 400 74V260H0Z" />
      <path fill={jaune} stroke={noir} strokeWidth="3" d="M166 261L236 226 184 227 258 201 200 171 260 181 231 115 289 158 295 82 314 147 363 101 345 160 407 131 357 182 417 185 360 207 402 247 334 229 346 270 299 237 260 277 267 234Z" />
      {/* Chevelure en aplats et boucles. */}
      <path fill={jaune} stroke={noir} strokeWidth="5" d="M-9 79Q-6 28 39 28Q67-4 108 18Q145 6 164 44Q191 53 176 98L162 154Q188 180 179 205Q190 211 203 206Q193 230 172 227L190 266H-5Z" />
      <path fill={noir} d="M-4 95Q30 46 67 65L160 65Q185 68 170 103L154 148 176 205 152 232 11 251-7 218Q22 204 13 174L-1 187Q11 154-4 133Z" />
      <path fill={trame} d="M8 106L23 45 64 25 85 61 24 126ZM163 177Q188 192 172 214L132 211Z" />
      <path fill={blanc} stroke={noir} strokeWidth="4.5" d="M-8 269V228Q21 211 61 213L75 156 125 161 128 203Q183 212 202 268Z" />
      <path fill={peau} d="M59 218L78 155 122 173 132 209 117 253Z" />
      <path fill={noir} d="M70 168L118 184 128 205 97 235Z" />
      <path fill={rouge} stroke={noir} strokeWidth="4" d="M-12 236L45 202 70 194 117 257 141 205 175 221 203 264H-12Z" />
      <path fill={noir} d="M26 261L50 205 49 243 62 232 51 262ZM135 261L154 222 157 248 168 260Z" />
      <path fill={blanc} stroke={noir} strokeWidth="4" d="M48 87L105 47 153 65Q171 79 168 115L163 139 167 167 148 200Q143 211 130 210L94 195 62 162Q47 165 36 144Q31 125 49 129Z" />
      <path fill={peau} d="M46 89L106 59 154 75 140 94 118 101 111 130 80 136 101 158 124 199 92 190 58 157 45 151Z" />
      <path fill={noir} d="M65 118L60 148 43 118 48 76 103 58 81 83Q113 71 123 53Q124 78 65 96ZM129 59Q157 86 165 88L168 77Z" />
      <path fill={jaune} stroke={noir} strokeWidth="3" d="M-8 101Q16 83 63 66Q101 56 113 25Q81 34 63 42Q22 45-8 79" />
      <path fill={jaune} stroke={noir} strokeWidth="3.5" d="M114 27Q122 61 160 75L173 94Q178 70 163 50Q138 23 114 27Z" />
      <path fill="none" stroke={noir} strokeWidth="2.7" d="M10 72Q24 47 75 48M61 30Q83 14 102 26M11 105Q29 88 64 79M129 37Q140 55 162 62M37 158Q22 174 32 186L40 179M15 152Q17 132 35 113M53 139L45 135Q43 146 55 150" />
      <path fill={jaune} stroke={noir} strokeWidth="4" d="M33 115Q3 143 21 171Q26 191-6 191L-4 208Q49 214 49 179Q51 167 38 159Q18 148 33 115Z" />
      <path fill={noir} d="M-3 198Q31 208 38 179Q36 216-3 203ZM75 91Q98 70 116 96Q96 84 78 98ZM135 91Q155 69 164 92Q151 83 136 98Z" />
      {/* Lunettes papillon, regard, lèvres. */}
      <g stroke={noir}>
        <path strokeWidth="3.5" fill={rouge} d="M42 110L42 101 69 101Q90 96 121 106Q132 101 141 105L181 94 176 113Q175 141 153 138Q138 136 138 118Q132 112 127 119Q127 140 101 142Q76 144 69 116L57 109Z" />
        <path strokeWidth="2.5" fill={blanc} d="M76 107Q98 102 120 112Q124 135 100 136Q80 136 76 107ZM144 112L171 103Q172 130 158 132Q144 135 144 112Z" />
        <path strokeWidth="2" fill="none" d="M80 120Q97 101 114 120M147 117Q158 103 168 114M131 121L142 146Q140 150 131 149M119 150L124 147" />
        <path fill={noir} d="M88 115L84 111 91 113 88 108 97 112 85 119ZM162 111L168 106 166 112Z" />
        <ellipse cx="104" cy="120" rx="6.5" ry="9" />
        <ellipse cx="161" cy="118" rx="5" ry="8" />
        <path fill={rouge} strokeWidth="2.4" d="M113 172Q121 151 132 159Q143 154 149 172Q145 186 134 187Q119 187 113 172Z" />
        <path fill={noir} d="M120 171Q132 152 143 172Q138 185 128 180Z" />
        <path stroke="none" fill={blanc} d="M123 168Q133 159 141 168Z" />
        <circle cx="55" cy="157" r="8" fill={blanc} strokeWidth="3" />
        <circle cx="49" cy="181" r="12" fill={bleu} strokeWidth="3" />
      </g>
      <g fill={blanc}>
        <circle cx="106" cy="116" r="2.4" /><circle cx="162" cy="115" r="2" /><circle cx="46" cy="177" r="3" />
      </g>
      <path fill={noir} d="M176 136L193 126 197 132ZM182 145L205 145 204 152ZM182 156L194 161 191 166Z" />
      {/* Le papier file hors du cadre. */}
      <path fill={blanc} d="M163 220L280 179 294 183ZM175 243L306 199 296 207ZM220 249L318 218 280 235Z" />
      <g transform="translate(317 189) rotate(-17)" stroke={noir} strokeWidth="4">
        <path fill={noir} d="M-39-55L42-52Q24-12 40 56L-47 57Q-64 4-39-55Z" />
        <path fill={blanc} d="M-44-61L37-59Q21-11 35 52L-55 51Q-64 2-44-61Z" />
        <path fill={bleu} d="M-59 31L31 33Q31 48 42 39Q42 55 29 55H-47Q-60 55-59 31Z" />
        <path strokeWidth="7" d="M-32-43L8-42" />
        <path strokeWidth="3" d="M-36-28H18M-39-17H2M-42-6H11M-16 13H13" />
      </g>
      <text className="bang" x="226" y="188" transform="rotate(-16 226 188)" fontSize="39">ZIP !</text>
      <path stroke={noir} strokeWidth="4" fill={blanc} d="M223 99L181 133 198 88Q167 61 186 34Q208 4 293 9Q390 10 390 57Q394 99 323 108Q264 116 223 99Z" />
      <text x="284" y="45" fontSize="23">Facturé :</text>
      <text x="284" y="88" fontSize="44">86 € ?!</text>
    </svg>
  )
}

/** Le dirigeant rapproche le bon de la facture avant l'envoi. */
function Verification() {
  const id = useId()
  const trame = 'url(#' + id + ')'
  const peau = 'url(#' + id + '-peau)'
  return (
    <svg viewBox="0 0 400 260" aria-hidden="true" focusable="false">
      <defs>
        <Points id={id} couleur={noir} rayon={1.35} />
        <Points id={id + '-peau'} couleur={rouge} rayon={1.25} />
      </defs>
      <path fill={bleu} d="M0 0H400V260H0Z" />
      <path fill={trame} d="M0 0H193L119 213 31 260H0ZM309 0H400V260H130Z" />
      <path fill={blanc} d="M0 89L104 177 0 113ZM0 147L102 182 0 153ZM0 212L109 183 0 231ZM140 186L312 0H339ZM146 205L407 93 410 114ZM133 187L225 0H251Z" />
      <path fill={jaune} d="M154 182L406 27 406 49ZM22 260L111 196 51 260Z" />
      {/* Veste à revers, chemise et cravate. */}
      <g stroke={noir} strokeWidth="4">
        <path fill={noir} d="M166 271Q179 212 225 201L259 186 330 151 410 204V279Z" />
        <path fill={jaune} d="M263 147L328 115 340 177 272 242 249 216Z" />
        <path fill={peau} stroke="none" d="M270 156L328 123 338 176 271 231 255 214Z" />
        <path fill={noir} d="M273 210L312 169 270 177 249 205Z" />
        <path fill={blanc} d="M222 199L246 176 265 216 337 158 350 174 294 271 239 268Z" />
        <path fill={rouge} d="M249 226L268 212 290 232 271 248 277 264H245L255 246Z" />
        <path fill={blanc} d="M243 173L266 214 245 236 231 195ZM266 214L297 239 348 172 334 150Z" />
        <path fill={bleu} d="M239 269L219 237 225 224 202 220 222 190 234 184 248 269ZM293 272L347 167 370 184 353 211 373 216Z" />
        <path stroke="none" fill={trame} d="M294 269L347 169 361 190 350 210 371 216Z" />
        <path stroke={blanc} strokeWidth="2" fill="none" d="M364 194L393 213 368 206M381 246L398 224" />
      </g>
      {/* Profil aux tempes argentées. */}
      <path fill={jaune} stroke={noir} strokeWidth="5" d="M245 63Q220 87 234 115L212 142Q210 149 231 150L235 163 230 166 239 175Q237 206 260 204Q303 197 318 169L330 148Q355 148 359 118Q362 95 338 100L331 60Z" />
      <path fill={peau} d="M237 100Q250 58 258 63L338 82 336 110 352 105 344 139 320 147 310 165 273 195 241 178 257 145 264 122 292 100 252 92Z" />
      <path fill={noir} d="M233 92Q205 73 222 50Q233 27 273 29Q308 4 349 29Q389 30 377 79L386 73Q382 101 360 122Q359 90 340 112L325 130 315 112 309 81Q280 92 254 77Z" />
      <path fill={blanc} d="M226 67Q229 34 268 39Q306 16 337 33Q306 30 288 44Q337 25 361 56Q337 43 309 50L280 65 302 48Q259 67 243 60L258 48Q233 53 226 67Z" />
      <path fill={blanc} d="M316 79L360 70Q330 80 325 90L350 81 324 105 323 94Z" />
      <path fill={trame} d="M317 75L359 73 331 103 324 111Z" />
      <path fill={noir} d="M232 108L255 98 264 106 257 110 249 107 234 114ZM265 112Q287 87 305 114Q285 103 265 119ZM241 157Q246 151 262 152L280 158 262 159Z" />
      <path fill={blanc} stroke={noir} strokeWidth="2" d="M266 123Q279 110 299 121Q281 132 266 123ZM232 122L241 113 249 116Q244 125 232 122Z" />
      <ellipse cx="276" cy="122" rx="5" ry="6" /><circle cx="238" cy="119" r="4" />
      <path stroke={noir} fill="none" strokeWidth="3" d="M253 111L231 141 243 145M272 134Q288 136 295 129M294 135L300 132M338 121Q358 97 350 124L340 137M253 91L270 89M268 150L284 162" />
      <path fill={noir} d="M236 164Q263 168 284 157Q269 175 239 169ZM236 181L255 185 265 177 283 177Q305 158 317 132L328 137 321 170Q310 198 263 209Q237 213 236 181Z" />
      <path fill={blanc} d="M255 191L285 181 267 193 300 180 272 199 287 194 260 204 250 198Z" />
      <path stroke={noir} strokeWidth="2" fill="none" d="M286 142L298 141M254 173L262 173" />
      {/* Le bon : silhouette du compresseur hermétique et contrôle de la ligne. */}
      <g transform="translate(103 203) rotate(-12)" stroke={noir} strokeWidth="4">
        <rect x="-68" y="-89" width="147" height="184" rx="8" fill={noir} />
        <rect x="-72" y="-94" width="146" height="182" rx="7" fill={jaune} />
        <path fill={blanc} d="M-59-80H61V76H-59Z" />
        <path fill={bleu} d="M-27-85H-12Q0-111 13-85H31V-70H-27Z" />
        <circle cy="-85" r="3" fill={blanc} stroke="none" />
        <path strokeWidth="6" d="M-43-55H34" />
        <path strokeWidth="3" d="M-43-42H8M-43 25H8M-43 36H24M-43 47H-18" />
        <path fill={noir} d="M-38 9V-10Q-38-25-24-25H-17Q-5-25-5-10V9ZM-44 10H2M-43-8H1M-15-23V-31H4" />
        <path fill="none" stroke={blanc} strokeWidth="3" d="M-32-14Q-31-19-25-19" />
        <circle cx="55" cy="-2" r="32" fill={jaune} />
        <path fill={noir} stroke="none" d="M27-3L38-10 50 2 82-33 91-25 50 19Z" />
      </g>
      <path stroke={noir} strokeWidth="4" fill={jaune} d="M151 272Q137 234 156 224L173 203Q183 195 189 208L183 222 205 216Q220 214 216 229Q224 237 216 244Q222 255 214 264Z" />
      <path fill={peau} d="M164 272L155 248 188 230 213 226 215 263Z" />
      <path stroke={noir} strokeWidth="3" fill="none" d="M182 222Q156 235 174 245L215 229M178 244Q171 257 188 255L216 244M184 255L188 265" />
      <path fill={blanc} stroke={noir} strokeWidth="4" d="M22 30C59 1 199 1 239 28Q260 46 243 72L216 86 225 118 188 93C109 108 33 97 15 71Q2 51 22 30Z" />
      <text x="130" y="46" fontSize="21" textLength="205" lengthAdjust="spacingAndGlyphs">La pièce est sur le bon.</text>
      <text x="130" y="73" fontSize="21" textLength="205" lengthAdjust="spacingAndGlyphs">On vérifie avant l'envoi.</text>
    </svg>
  )
}

export function BandeDessinee() {
  return (
    <div
      className="relais-bd"
      role="img"
      aria-label="Le technicien devant la vitrine : « J’ai changé le compresseur ! » La facture part. La comptable s’étonne : « Facturé : 86 € ?! » Le dirigeant avec Relais : « La pièce est sur le bon. On vérifie avant l’envoi. »"
    >
      <Intervention />
      <Facturation />
      <Verification />
    </div>
  )
}
