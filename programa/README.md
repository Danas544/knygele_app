# Knygelė: automobilio knygelė Volvo Sensus ekrane

Kada keisti tepalus, iki kada galioja techninė apžiūra ir draudimas, kada keistos padangos ir kiek visa tai kainavo. Neoficiali programa Volvo Sensus blokams (IHU 3.0, 3.1 ir 3.2; su 3.0 ir 3.1 automobilyje nebandyta), su Volvo nesusijusi. Internetą naudoja tik įrašų kopijai ir tik prisijungus prie savo GitHub, automobilio signalų neskaito ir nesiunčia.

Viename automobilyje (XC60 T8, IHU 3.2) veikė 0.4.0. Naujesnė bandyta tik kompiuteryje ir ARM emuliatoriuje.

## Kaip ji skaičiuoja

- **Rida.** Sensus savo programoms ridos neduoda, todėl ją įrašo savininkas. Tarp įrašų programa ją spėja pagal vidutinę dienos ridą (kai yra bent du įrašai su dviejų savaičių tarpu, kitaip – pagal nurodytą metinę) ir taip ir parašo: „Spėjama rida“.
- **Tepalai.** Kas 15 000 km arba kas metus, kas ateis pirmiau. Galima keisti.
- **Kiek rodo automobilis.** Jis skaičiuoja nuo 30 000 km. Įrašius, kiek rodo iki serviso, tepalams lieka 15 000 km mažiau: rodo 21 300, tepalams liko 6 300.
- **Techninė apžiūra** siūloma kas 2 metus, **draudimas** – metams, tiksli diena parenkama kalendoriuje.
- **Padangos.** Nieko vesti nereikia: vasarinės nuo balandžio 1 d., žieminės iki lapkričio 10 d. ([KET draudžia vasarines nuo lapkričio 10 d. iki kovo 31 d.](https://www.wheelstreet.lt/straipsniai/ziemines-padangos-kada-privalomos)). Kol nepažymėta kitaip, laikoma, kad uždėtos tinkamos.
- **Filtrai.** Registruojant tepalus ar servisą, kartu galima pažymėti salono ir oro filtrus.
- Ekrane minimi filtrų, žvakių, skysčio ir diržo terminai yra iš [Volvo JAV lentelės įkraunamiems hibridams, 2025 m.](https://www.volvocars.com/us/l/factory-scheduled-maintenance/), mylios suapvalintos į kilometrus. Kitų metų automobiliui jie gali skirtis, todėl patys neįjungiami. Dėl greičių dėžės žr. [Volvo aprašymą](https://www.volvocars.com/mt/support/car/s60/20w17/article/b0804d54c7fc096bc0a81f6f065ad63e/a5b5890fc7fcab10c0a81f6f75501c43/b51abbf67feb476ec0a8015139ecc710).
- Kitiems darbams intervalo programa nespėja: jį nurodo savininkas pagal serviso knygelę.
- Ji nieko neprimena, kol neatidaryta.

Įrašai laikomi automobilyje: `data/book.json`, šalia – ankstesnė kopija `book.json.bak`. Pašalinus programą, jie gali dingti, todėl yra kopija savininko privačioje GitHub saugykloje (`core/cloud.c`): prisijungiama kodu telefone (GitHub „device flow“, `core/github.h`), leidimas laikomas `data/cloud.json`, į žurnalą nerašomas. Svetima ar nežinoma knygelė saugykloje be klausimo neperrašoma.

## Kompiuteryje

```
pip install ziglang PySide6-Essentials pillow pefile unicorn
python build.py host                 paslauga kompiuteriui
python tools/preview.py              langas; --fresh pradeda nuo tuščios knygelės
python tests/test_service.py         skaičiavimai
python tests/test_turn.py            padangos pagal sezoną, filtrai kartu, internete pataisyti įrašai
python tests/test_screens.py         ekranai, valdomi palietimais
python tests/test_cloud.py           kopija internete su netikru GitHub
python tests/test_cloud_screens.py   jos ekranai
python tests/test_cloud_lost.py      kopija, kai kas nors sugenda
python build.py package              failai automobiliui: build/pkg
python tests/emulate.py              ta pati ARM programa emuliatoriuje (CPU=A15 – IHU 3.2); old, copy, github – kiti bandymai
```

## Sandara

`core/` – paslauga C kalba (`book.c` – visa logika, `api.c` – adresai ekranui, tik 127.0.0.1:47200), `qml/` – ekranai (Qt 5.1), `view/` – programa, kurią paleidžia blokas, `ihu/` – kompiliavimas ARM WinCE.

Padaryta iš „Kuras LT“, o ta – iš [Fuel for the Sensus](https://github.com/nis057489/SensusFuel) ir [Weather for Sensus](https://github.com/aaayd/SensusWeather). Licencija ta pati: PolyForm Noncommercial 1.0.0 (`LICENSE.md`), kitų darbai – `THIRD-PARTY.md`.
