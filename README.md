# Liikuntadatan analyysi

Streamlit-sovellus Phyphox-sovelluksella tallennetun kiihtyvyys- ja GPS-datan
analysointiin. Sovellus näyttää kaksi askelmääräarviota, keskinopeuden,
kuljetun matkan ja askelpituuden sekä kiihtyvyyskuvaajat ja GPS-reitin.

## Käynnistys

Asenna riippuvuudet ja käynnistä sovellus projektin juuresta:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Julkisesta GitHubista voi käynnistää suoraan:

```bash
streamlit run https://raw.githubusercontent.com/jry2014/projektitehtava/main/app.py
```

Sovellus lukee kiihtyvyys- ja GPS-datan saman repositorion raw-tiedostoista.
Sivupalkissa voi rajata alku- ja loppuaikaa sekä valita kiihtyvyyskomponentin.
Kuvaajat piirretään Streamlitillä ja reittikartta Foliumilla.

Kiihtyvyys suodatetaan taajuusalueelle 0,5–3,5 Hz. Suodatetun signaalin
askelmäärä lasketaan huippujen perusteella ja Fourier-arvio hallitsevan
kävelytaajuuden sekä mittausajan tulona. GPS-matka lasketaan peräkkäisten
sijaintipisteiden etäisyyksien summana; yli 12 m/s nopeutta vastaavat
pistevälit jätetään pois GPS-hyppyjen vähentämiseksi. Askelarvioiden
tulkitsemiseen tarvitaan riittävän tiheä, alkuperäinen kiihtyvyysdata;
interpolointi ei luo puuttuvaa mittausresoluutiota.
