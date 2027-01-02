# Knygelė

Automobilio knygelė „Volvo Sensus“ ekrane: kada keisti tepalus, iki kada galioja techninė apžiūra ir draudimas, kada keistos padangos ir kiek visa tai kainavo.

| Darbai | Tepalai | Išlaidos |
|---|---|---|
| <img src="nuotraukos/darbai.png" alt="Darbų sąrašas: kiek liko iki tepalų ir serviso" width="270"> | <img src="nuotraukos/tepalai.png" alt="Tepalai: liko 5 850 km" width="270"> | <img src="nuotraukos/islaidos.png" alt="Metų išlaidos pagal mėnesius ir rūšis" width="270"> |

Nuotraukos iš kompiuterio, skaičiai bandomieji.

- Tepalai skaičiuojami kas 15 000 km arba kas metus, kas ateis pirmiau. Automobilis pats skaičiuoja nuo 30 000 km, todėl užtenka įrašyti, kiek jis rodo iki serviso: rodo 21 300, tepalams liko 6 300.
- Ridos „Sensus“ savo programoms neduoda. Ją įrašo savininkas, o tarp įrašų programa ją spėja ir taip parašo.
- Pylimai iš [Kuras LT](https://github.com/Danas544/kuras_app) („Įpyliau čia“) atsiranda išlaidose patys. Iš jų skaičiuojamos tikros sąnaudos nuo bako iki bako. Jei įrašyta rida neįtikėtina, ji pažymima ir į skaičiavimus neįtraukiama.
- Primena tik atidaryta: pati nepasileidžia.
- Įrašai laikomi automobilyje. Jei nori, jų kopija siunčiama į **tavo paties privačią GitHub saugyklą**, iš jos knygelę galima susigrąžinti. Neprisijungus programa interneto nenaudoja.

**Automobilyje dar nebandyta.** Bandyta kompiuteryje ir ARM emuliatoriuje. Tai neoficiali programa, su „Volvo“ nesusijusi, naudoji savo rizika. Pildyk ją stovėdamas.

## Įdiegimas

Skirta IHU 3.0, 3.1 ir 3.2 (su 3.0 ir 3.1 automobilyje dar nebandyta), diegiama per [Homebrew](https://github.com/aaayd/SPAppstore): **Repositories → Add repository**, įrašyk `Danas544/volvo-apps`, sąraše pasirink **Knygelė**.

## Kopija internete

Kiekvienas naudoja savo GitHub paskyrą ir savo saugyklą, todėl kitų įrašų nemato niekas. Rakto programoje nėra.

1. Automobilyje, stovint: **Knygelė → nustatymai → Kopija internete**.
2. Jei saugyklos neturi, spausk **Dar neturiu saugyklos**, nuskenuok QR ir sukurk **privačią** saugyklą.
3. Spausk **Prisijungti telefonu**, nuskenuok QR ir GitHub puslapyje įvesk ekrane rodomą kodą.
4. Nuskenuok dar kartą ir pasirink **Only select repositories** bei tik knygelės saugyklą.

Kopija išsiunčiama po kiekvieno pakeitimo, kai programa atidaryta ir yra internetas. Jei failą saugykloje pataisysi kompiuteryje, atidaryta programa jį pasiims pati, kai automobilyje nuo paskutinės kopijos nieko nekeista. Jei keista abiejose vietose arba saugykloje yra kita knygelė, programa klausia, kurią palikti. Ar saugykla privati, tikrinama prieš kiekvieną siuntimą, į viešą nesiunčiama.

Leidimas automobilyje laikomas paprastame faile, todėl parduodamas automobilį spausk **Atsijungti** arba panaikink jį [GitHub nustatymuose](https://github.com/settings/installations). Jei programos neatidarysi 6 mėnesius, reikės prisijungti iš naujo.

## Kodas

Viskas aplanke [`programa/`](programa), ten ir [aprašymas, kaip surinkti ir išbandyti](programa/README.md). `Paleisti-kompiuteryje.cmd` atidaro programą kompiuterio lange. Jis tikisi Python aplinkos gretimame aplanke `kuras_app/.venv`.

## Licencija

Pakeista [Fuel for the Sensus](https://github.com/nis057489/SensusFuel), PolyForm Noncommercial 1.0.0 ([LICENSE.md](programa/LICENSE.md), [THIRD-PARTY.md](programa/THIRD-PARTY.md)).
