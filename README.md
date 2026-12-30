# Knygelė

Automobilio knygelė „Volvo Sensus“ ekrane: kada keisti tepalus, iki kada galioja techninė apžiūra ir draudimas, kada keistos padangos ir kiek visa tai kainavo.

| Darbai | Tepalai | Išlaidos |
|---|---|---|
| <img src="nuotraukos/darbai.png" alt="Darbų sąrašas: kiek liko iki tepalų ir serviso" width="270"> | <img src="nuotraukos/tepalai.png" alt="Tepalai: liko 5 850 km" width="270"> | <img src="nuotraukos/islaidos.png" alt="Metų išlaidos pagal mėnesius ir rūšis" width="270"> |

Nuotraukos iš kompiuterio, skaičiai bandomieji.

- Tepalai skaičiuojami kas 15 000 km arba kas metus, kas ateis pirmiau. Automobilis pats skaičiuoja nuo 30 000 km, todėl užtenka įrašyti, kiek jis rodo iki serviso: rodo 21 300, tepalams liko 6 300.
- Ridos „Sensus“ savo programoms neduoda. Ją įrašo savininkas, o tarp įrašų programa ją spėja ir taip parašo.
- Primena tik atidaryta: pati nepasileidžia.
- Interneto nenaudoja. Įrašai lieka automobilyje, o pašalinus programą gali dingti.

**Automobilyje dar nebandyta.** Bandyta kompiuteryje ir ARM emuliatoriuje. Tai neoficiali programa, su „Volvo“ nesusijusi, naudoji savo rizika. Pildyk ją stovėdamas.

## Įdiegimas

Skirta IHU 3.2, diegiama per [Homebrew](https://github.com/aaayd/SPAppstore): **Repositories → Add repository**, įrašyk `Danas544/volvo-apps`, sąraše pasirink **Knygelė**.

## Kodas

Viskas aplanke [`programa/`](programa), ten ir [aprašymas, kaip surinkti ir išbandyti](programa/README.md). `Paleisti-kompiuteryje.cmd` atidaro programą kompiuterio lange. Jis tikisi Python aplinkos gretimame aplanke `kuras_app/.venv`.

## Licencija

Pakeista [Fuel for the Sensus](https://github.com/nis057489/SensusFuel), PolyForm Noncommercial 1.0.0 ([LICENSE.md](programa/LICENSE.md), [THIRD-PARTY.md](programa/THIRD-PARTY.md)).
