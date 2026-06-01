# -*- coding: utf-8 -*-
"""Insert MANUALNA TRANSKRYPCJA Z OBRAZU sections (visual OCR of image-heavy
slides) into the master transcript, before each slide's OPIS WIZUALNY heading.

OCR source: rendered_pages/page-NN.png read visually + cropped/upscaled with sips.
Dense GWI/DataReportal country charts (52, 65, 104) are read from the render and
explicitly flagged as approximate at the least-legible bars."""
import re, io

F = 'marketing_internetowy_128_slides_full_transcript.md'

DISCLAIMER = ("ODCZYT Z RENDERU STRONY (rendered_pages) — długi ranking krajów; "
              "wartości przy najmniej czytelnych słupkach są przybliżone (±~0,5 p.p.).")

MANUAL = {}

MANUAL[6] = """Slajd zawiera wyłącznie okładki książek z listy literatury ze slajdu 5
(brak dodatkowego tekstu poza okładkami):
- Mazurek, G. (red.) – „E-marketing. Planowanie, narzędzia, praktyka” (Poltext)
- Chaffey, D. & Ellis-Chadwick, F. – „Digital Marketing: Strategy, Implementation and Practice” (Pearson)
- Królewski, J. & Sala, P. – „E-marketing. Współczesne trendy” (PWN)
- Bianchi, A. – „Driving Consumer Engagement in Social Media: Influencing Electronic Word of Mouth” (Routledge)"""

MANUAL[19] = """Wykres warstwowy (stacked area) „Content-Driven Ad Revenue Share by Channel” – WPP Media.
Oś X: lata 2000–2030. Pokazuje UDZIAŁ przychodów reklamowych wg kanału w czasie (suma = 100%).
Kanały od dołu wykresu: Newspapers, Magazines, Audio, TV, Digital, Social/Other, Gaming.
Trend: udział prasy (Newspapers ~35% w 2000) i TV systematycznie maleje; Digital + Social/Other + Gaming
rośnie i dominuje rynek do 2030 r. (Na wykresie nie ma podpisanych wartości procentowych – to wykres udziałów.)"""

MANUAL[20] = """Tabela: 20 najczęściej odwiedzanych stron internetowych w Polsce.
Kolumny: # | WEBSITE | TOTAL VISITS (śr. mies.) | UNIQUE VISITORS (śr. mies.) | AVG TIME PER VISIT | AVG PAGES PER VISIT
01  GOOGLE.COM      1,10 B   30,6 M   10M 55S   9,36
02  YOUTUBE.COM     530 M    19,3 M   20M 24S   13,80
03  FACEBOOK.COM    334 M    19,2 M   10M 32S   11,69
04  ONET.PL         228 M    21,0 M   4M 49S    5,22
05  WP.PL           207 M    15,9 M   6M 13S    7,60
06  ALLEGRO.PL      151 M    22,3 M   6M 34S    9,63
07  INTERIA.PL      139 M    15,7 M   4M 00S    5,14
08  INSTAGRAM.COM   95,0 M   13,4 M   7M 46S    12,27
09  CHATGPT.COM     86,1 M   6,63 M   14M 43S   4,10
10  OLX.PL          78,3 M   11,9 M   8M 43S    10,75
11  WIKIPEDIA.ORG   76,9 M   16,3 M   2M 43S    3,73
12  O2.PL           69,8 M   9,46 M   3M 22S    4,91
13  GOOGLE.PL       67,2 M   8,04 M   5M 48S    17,38
14  PUDELEK.PL      51,4 M   6,88 M   3M 24S    2,05
15  X.COM           50,1 M   5,50 M   10M 08S   8,29
16  TEMU.COM        49,6 M   12,0 M   5M 04S    5,27
17  PORNHUB.COM     49,1 M   6,83 M   7M 09S    7,71
18  OTOMOTO.PL      42,0 M   7,94 M   7M 10S    7,44
19  FAKT.PL         41,0 M   9,22 M   1M 37S    2,67
20  MEDIAEXPERT.PL  38,7 M   15,2 M   3M 44S    3,93
(Źródło: WeAreSocial Digital 2026 Poland / DataReportal. Wartości odczytane z renderu – drobne odchylenia możliwe.)"""

MANUAL[41] = """Przykłady mailingu promocyjnego (screenshoty maili – treść body jest grafiką):
- Mail marki TOMMY HILFIGER: program lojalnościowy, „LIMITED SELECTION”, numer lojalnościowy, hasło „NIE ZAPOMNIJ…”.
- Mail typu przypomnienie („NIE ZAPOMNIJ”) z kodem kreskowym / biletem.
Czytelne hasło przewodnie slajdu: „NIE ZAPOMNIJ…” (przykład maila przypominającego/lojalnościowego).
Drobny tekst treści maili jest nieczytelny w rozdzielczości renderu."""

MANUAL[42] = """Kolejne przykłady mailingu (screenshoty):
- Mail z sekcjami „KLUBOWE HITY” i „PREZENT URODZINOWY”, przyciskiem CTA „DOWIEDZ SIĘ WIĘCEJ”
  oraz stopką z ikonami korzyści (BEZPŁATNA DOSTAWA / ZWROTY / itp.).
- Mail „DOŁĄCZ DO KLUBU” / „PREZENT URODZINOWY”.
Ilustrują e-mail marketing lojalnościowy (klub) i okolicznościowy (np. urodzinowy). Drobny tekst nieczytelny w renderze."""

MANUAL[48] = """Wykres słupkowy: łączny czas oglądania reklamy (w sekundach):
- Kontent internetowy: 0,90 s
- Kontent prasowy: 1,17 s
Wniosek: reklama w kontekście treści prasowych jest oglądana dłużej niż w kontekście treści internetowych.
Źródło: PBC (2017), badanie eyetrackerem – Kantar Millward Brown (N=200) i GFK Polonia (N=60)."""

MANUAL[52] = """Wykres słupkowy: % internautów (16–64 lata) korzystających z AD BLOCKERÓW wg krajów
(WeAreSocial Digital 2025 / DataReportal / GWI). """ + DISCLAIMER + """
Ranking malejąco (kraj – %):
Indonezja 39,7; Chiny 38,6; Węgry 37,6; Chorwacja 36,9; Serbia 36,8; Wietnam 36,6; Grecja 34,6;
Izrael 34,1; Portugalia 33,9; Tajwan 33,7; Rosja 33,3; Norwegia 33,1; Nowa Zelandia 32,8; Niemcy 32,7;
Hiszpania 32,7; USA 32,7; Turcja 32,6; Kanada 32,5; Austria 32,3; Szwecja 32,2; POLSKA 32,1; RPA 32,1;
Malezja 32,1; Francja 32,0; Bułgaria 31,5; WORLDWIDE 31,3; Brazylia 31,3; Egipt 31,1; Hongkong 30,8;
Holandia 30,5; Nigeria 29,9; Singapur 29,8; Czechy 29,0; Szwajcaria 29,0; Irlandia 28,7; Australia 28,5;
ZEA 28,5; Rumunia 28,4; Belgia 27,7; Arabia Saudyjska 27,7; Dania 27,5; Wielka Brytania 27,2; Włochy 26,8;
Filipiny 26,4; Argentyna 26,0; Chile 25,6; Indie 25,4; Kenia 24,9; Maroko 24,1; Kolumbia 23,8;
Tajlandia 23,7; Meksyk 21,8; Korea Płd. 18,5; Japonia 16,9; Ghana 6,6.
Kluczowe (pewne): Polska ~32%, średnia światowa ~31%, najwyżej Indonezja/Chiny (~38–40%), najniżej Ghana (~6,6%)."""

MANUAL[53] = """Wykres słupkowy grupowany: % korzystających z ad blockerów wg WIEKU i PŁCI (KOBIETY / MĘŻCZYŹNI):
- 16–24 lata:  K 28,8%  |  M 35,5%
- 25–34 lata:  K 30,7%  |  M 35,4%
- 35–44 lata:  K 31,0%  |  M 34,5%
- 45–54 lata:  K 26,4%  |  M 31,9%
- 55–64 lata:  K 22,3%  |  M 29,9%
- 65+ lat:     K 23,0%  |  M 31,2%
Wniosek: mężczyźni częściej niż kobiety korzystają z ad blockerów w każdej grupie wiekowej; użycie spada z wiekiem.
Źródło: WeAreSocial (2025) Digital 2025."""

MANUAL[59] = """Infografika DataReportal dla POLSKI:
- Liczba tożsamości użytkowników mediów społecznościowych: 27,1 mln
- Udział w całej populacji: 71,3%
Wykres słupkowy – udział użytkowników mediów społecznościowych w populacji wg lat:
2000: 0,6% | 2001: 1,3% | 2002: 2,2% | 2003: 3,3% | 2004: 4,3% | 2005: 6,1% | 2006: 7,3% | 2007: 8,9% |
2008: 10,2% | 2009: 12,9% | 2010: 17,2% | 2011: 20,3% | 2012: 23,4% | 2013: 25,1% | 2014: 27,5% |
2015: 29,3% | 2016: 35,6% | 2017: 40,7% | 2018: 44,1% | 2019: 46,8% | 2020: 52,3% | 2021: 57,0% |
2022: 59,9% | 2023: 63,1% | 2024: 66,1% | 2025: 68,7%
Adnotacje na osi: FRIENDSTER (mar 2003), MYSPACE (sie 2003), FACEBOOK (lut 2004).
Źródło: WeAreSocial (2025) Digital 2026 / DataReportal. (Wartości odczytane z renderu.)"""

MANUAL[60] = """Wykres słupkowy poziomy: odsetek internautów zarejestrowanych w serwisach społecznościowych wg wieku:
- 18–24 lata: 98
- 25–34 lata: 97
- 35–44 lata: 88
- 45–54 lata: 80
- 55–64 lata: 55
- 65 lat i więcej: 42
Źródło: CBOS, Komunikat z badań Nr 60/2025."""

MANUAL[64] = """Tabela 5 platform – Rola oraz „Jak konsumenci z niej korzystają?” (treść komórek z grafiki):
- FACEBOOK → SOCIAL NETWORKING & NEWS: Aktualności od znajomych, rodziny i dotyczące zainteresowań.
  Budowanie i podtrzymywanie więzi (grupy, Messenger).
- TIKTOK → ENTERTAINMENT & DISCOVERY: Zabawa, humor i ucieczka od rzeczywistości. Wyszukiwarka Gen Z.
  Przestrzeń do wyrażania kreatywności.
- INSTAGRAM → INSPIRATION & ENGAGEMENT: Autopromocja i autoekspresja. Upamiętnianie chwil. Poszukiwanie inspiracji.
- YOUTUBE → SEARCH & EDUCATION: Poszukiwanie informacji i nauka (DIY, samokształcenie, treści eksperckie).
  Rozrywka i relaks (muzyka, filmy).
- LINKEDIN → PROFESSIONAL NETWORKING: Budowanie sieci kontaktów zawodowych. Zdobywanie nowych umiejętności.
  Poszukiwanie pracy.
Źródło: opracowanie własne na podstawie Accenture (2020) Effective Social Media & Content Strategy."""

MANUAL[65] = """Wykres słupkowy: % internautów używających mediów społecznościowych jako ŹRÓDŁA INFORMACJI o markach/produktach
(WeAreSocial Digital 2026 / DataReportal / GWI). """ + DISCLAIMER + """
Ranking malejąco (kraj – %):
Nigeria 98,7; Maroko 94,7; Kenia 92,8; Wietnam ~84,6; Ghana 81,3; Meksyk 81,2; Arabia Saudyjska 81,2;
Kolumbia 79,5; Filipiny 79,4; Chiny 78,9; Indonezja 78,9; Indie 78,0; Brazylia 77,7; ZEA 77,4; Argentyna 77,5;
Chile 77,0; RPA 75,5; Egipt 75,0; Malezja 74,3; Serbia 73,6; Turcja 73,5; WORLDWIDE 72,1; Tajlandia 71,3;
Hongkong 71,3; Izrael 71,0; Chorwacja 67,5; Bułgaria 67,0; Tajwan 64,8; Portugalia 64,5; Singapur 64,5;
Grecja 63,8; Norwegia 63,8; Rumunia 62,4; POLSKA 61,1; Irlandia 60,5; Nowa Zelandia 60,1; Węgry 60,0;
Australia 59,6; Hiszpania 59,6; Rosja 59,0; USA 55,7; Kanada 54,1; Czechy 52,7; Włochy 52,0; Francja 50,0;
Korea Płd. 49,8; Wielka Brytania 49,3; Szwecja 48,8; Dania 47,7; Holandia 47,0; Szwajcaria 46,8; Niemcy 45,7;
Austria 44,0; Japonia 43,0; Belgia 41,3.
Kluczowe (pewne): Polska ~61%, średnia światowa ~72%, najwyżej Nigeria (~99%), najniżej Belgia (~41%)."""

MANUAL[74] = """Wykres słupkowy: Comment rate vs Share rate wg FORMATU treści:
- Image (obraz):        Comment rate 0,035  |  Share rate 0,105
- Animation (animacja): Comment rate 0,051  |  Share rate 0,114
- Video (wideo):        Comment rate 0,080  |  Share rate 0,172
Wniosek: wideo generuje najwyższe zaangażowanie (komentarze i udostępnienia).
Źródło: Bianchi, A. (2019). The influence of marketing communication in social media on electronic word of mouth. N=1040."""

MANUAL[75] = """Wykres słupkowy: Comment rate vs Share rate wg TYPU przekazu:
- Rational (racjonalny):        Comment rate 0,031  |  Share rate 0,120
- Emotional (emocjonalny):      Comment rate 0,041  |  Share rate 0,146
- Interactional (interakcyjny): Comment rate 0,096  |  Share rate 0,075
Wniosek: przekaz emocjonalny najmocniej napędza udostępnienia; interakcyjny – komentarze.
Źródło: Bianchi, A. (2019). N=1040."""

MANUAL[76] = """Wykres słupkowy: Comment rate / Share rate wg KATEGORII treści:
- Product characteristics:  0,031 / 0,125
- External articles:        0,014 / 0,169
- Customer reviews:         0,046 / 0,138
- Special offers:           0,031 / 0,049
- Contests:                 0,123 / 0,113
- Celebrities:              0,040 / 0,244
- Brand:                    0,043 / 0,107
- Inspiration:              0,038 / 0,109
- Events:                   0,045 / 0,150
- Feedback:                 0,055 / 0,069
- Festivity:                0,041 / 0,070
- Live transmissions:       0,283 / 0,050
Najwyższy share rate: Celebrities (0,244); najwyższy comment rate: Live transmissions (0,283).
Źródło: Bianchi, A. (2019). N=1040."""

MANUAL[77] = """Wykres kołowy: struktura RODZAJÓW TREŚCI publikowanych przez marki (suma = 100%):
- Product characteristics: 47%
- Inspiration:             10%
- Feedback:                7%
- Special offers:          6%
- Celebrities:             5%
- Festivity:               5%
- External articles:       4%
- Brand:                   4%
- Events:                  4%
- Contests:                3%
- Live transmissions:      3%
- Customer reviews:        2%
Tytuł „:(” sygnalizuje problem: marki publikują głównie treści o cechach produktu (47%) – najsłabiej angażujące
(por. slajd 76), a mało treści typu celebrities/live, które angażują najmocniej.
Źródło: Bianchi, A. (2019). N=1040."""

MANUAL[79] = """Audyt obrazu: slajd sekcyjny (divider) „Social media marketing trends 2026” – cały tekst jest już w RAW.
Tło: zdjęcie wydarzenia z banerem „MEETUP 404 – FUTURE OF MARKETING”. Brak dodatkowych danych do wyodrębnienia."""

MANUAL[80] = """Audyt obrazu: slajd sekcyjny (divider) – tytuł „1. BRAND ADVOCACY” i podtytuł „KOC marketing, Brand Advocates”
są już w RAW. Obraz dekoracyjny. Brak dodatkowych danych do wyodrębnienia."""

MANUAL[82] = """Audyt obrazu: slajd sekcyjny (divider) – tytuł „2. SOCIAL SEARCH” i podtytuł
„e-commerce features: shops, tags, live shopping” są już w RAW. Tło: screenshoty Instagram Shopping
(galeria zakupowa, oznaczone produkty, koszyk/płatność). Brak dodatkowych danych liczbowych."""

MANUAL[84] = """Screenshoty stron na Facebooku z przyciskami CTA (handel/rezerwacja przez Facebooka):
- IRCCS Ospedale San Raffaele: kampania „Non c'è cura senza ricerca.” / „Dona il tuo 5XMILLE”
  (codice fiscale 07636600962), przycisk akcji „Book Now”.
- H&M: oficjalna strona marki z przyciskiem „Shop Now”.
Ilustrują funkcje Facebooka: „Shop Now” (sklep) oraz „Book Now” (rezerwacja).
Source: facebook.com/ospedalesanraffaele."""

MANUAL[85] = """Audyt obrazu: slajd sekcyjny (divider) – tytuł „3. ARTIFICIAL INTELLIGENCE” i podtytuł
„AI generated content and virtual influencers” są już w RAW. Obraz: robot/android (dekoracyjny).
Brak dodatkowych danych do wyodrębnienia."""

MANUAL[100] = """Diagram: TYPY INFLUENCERÓW (twórców) wg platformy (centrum diagramu: „Influencerzy / Twórcy”):
- YouTube   → youtuberzy / youtuberki
- TikTok    → tiktokerzy / tiktokerki
- Instagram → instagramerzy / instagramerki
- Blogi     → blogerzy / blogerki
- Twitch    → streamerzy / streamerki
Źródło: Influencer marketing – zbiór dobrych praktyk, influencermarketing.org.pl."""

MANUAL[101] = """Wykres słupkowy: % platform wykorzystywanych we współpracy z influencerami:
- Instagram: 57,1%
- TikTok:    51,6%
- YouTube:   36,7%
- Facebook:  28,4%
- LinkedIn:  11,6%
Źródło: Influencer Marketing Hub (2025) Influencer Marketing Benchmark Report 2025."""

MANUAL[102] = """Diagram (zagnieżdżone okręgi): TYPY INFLUENCERÓW wg liczby obserwujących:
- MEGA:   1M+
- MACRO:  250K–1M
- MEDIUM: 100K–250K
- MICRO:  10K–100K
- NANO:   1K–10K"""

MANUAL[104] = """Wykres słupkowy: % użytkowników mediów społecznościowych OBSERWUJĄCYCH INFLUENCERÓW wg krajów
(WeAreSocial Digital 2025 / GWI). """ + DISCLAIMER + """
Ranking malejąco (kraj – %):
Filipiny ~44,9; Brazylia ~41,8; Maroko 35,6; RPA 33,6; Indonezja 32,2; Ghana 30,6; Nigeria 29,8; Malezja 29,3;
Chile 29,1; ZEA 28,6; Portugalia 28,5; Argentyna 28,0; Arabia Saudyjska 27,9; Nowa Zelandia 27,7; Irlandia 27,6;
Kolumbia 27,2; Kenia 26,6; Hiszpania 26,5; Meksyk 26,0; Tajlandia 25,8; Szwecja 24,7; Indie 24,6; Korea Płd. 24,6;
Egipt 23,8; POLSKA 23,6; Australia 23,2; Norwegia 23,2; Hongkong 23,1; Dania 23,0; Szwajcaria 22,5; WORLDWIDE 22,3;
Niemcy 21,9; Włochy 21,8; Serbia 21,3; Chorwacja 21,2; Grecja 21,0; USA 20,9; Francja 20,4; Wietnam 20,0;
Bułgaria 19,6; Holandia 19,2; Austria 19,1; Kanada 18,9; Singapur 18,5; Węgry 18,3; Izrael 18,1; Rumunia 18,0;
Belgia 17,5; Wielka Brytania 17,4; Tajwan 15,2; Czechy 14,6; Chiny 13,3; Japonia 10,2; Turcja (nieczytelne);
Rosja 6,7.
Kluczowe (pewne): Polska ~23,6%, średnia światowa ~22,3%, najwyżej Filipiny (~45%), najniżej Rosja (~6,7%)."""

MANUAL[106] = """Wykres słupkowy grupowany: % użytkowników mediów społecznościowych obserwujących influencerów
wg WIEKU i PŁCI (KOBIETY / MĘŻCZYŹNI):
- 16–24 lata:  K 30,8%  |  M 25,9%
- 25–34 lata:  K 27,8%  |  M 22,5%
- 35–44 lata:  K 23,6%  |  M 20,4%
- 45–54 lata:  K 18,8%  |  M 17,1%
- 55–64 lata:  K 13,7%  |  M 13,2%
- 65+ lat:     K 4,7%   |  M 4,0%
Wniosek: kobiety częściej obserwują influencerów niż mężczyźni; udział maleje z wiekiem.
Źródło: WeAreSocial (2025) Digital 2025."""

MANUAL[108] = """Wykres słupkowy grupowany: wskaźnik zaangażowania (Engagement Rate, %) na Instagramie
wg wielkości influencera, 2023 vs 2024:
- Nano (1K–10K):                2023: 2,19  |  2024: 1,73
- Micro (10K–50K):              2023: 0,99  |  2024: 0,68
- Mid-tier (50K–500K):          2023: 0,86  |  2024: 0,54
- Macro (500K–1M):              2023: 0,87  |  2024: 0,61
- Mega & Celebrities (>1M):     2023: 0,94  |  2024: 0,68
- Average ER (średnia):         2023: 1,85  |  2024: 1,59
Wniosek: im mniejszy influencer, tym wyższe zaangażowanie; ER spada rok do roku.
Źródło: HypeAuditor (2024) State of Influencer Marketing 2024: Trends and Performance Metrics."""

MANUAL[109] = """Piramida TYPY INFLUENCERÓW a CELE MARKETINGOWE – ocena (gwiazdki, max 4) dla
Visibility / Engagement / Conversion:
- All stars (szczyt):       Visibility 4 | Engagement 3 | Conversion 1
- Macro-influencers:        Visibility 3 | Engagement 2 | Conversion 1
- Micro-influencers:        Visibility 2 | Engagement 3 | Conversion 2
- Nano-influencers (baza):  Visibility 1 | Engagement 3 | Conversion 4
Wniosek: im wyżej w piramidzie (więksi influencerzy) – tym większy zasięg (Visibility); im niżej
(nano/micro) – tym wyższa konwersja i zaangażowanie."""

MANUAL[111] = """Wykres słupkowy grupowany: % influencerów dotkniętych oszustwami (fake followers / fraud)
wg wielkości profilu, 2023 vs 2024:
- Nano (1K–10K):             2023: 34,1%  |  2024: 31,9%
- Micro (10K–50K):           2023: 47,8%  |  2024: 45,3%
- Mid-tier (50K–500K):       2023: 49,3%  |  2024: 45,6%
- Macro (500K–1M):           2023: 56%    |  2024: 53,6%
- Mega & Celebrities (>1M):  2023: 58,5%  |  2024: 55,6%
Wniosek: im większy influencer, tym częściej zawyża liczbę obserwujących.
Źródło: HypeAuditor (2025) State of Influencer Marketing 2025: Trends and Performance Metrics."""

MANUAL[120] = """Audyt obrazu: treść tekstowa (ZALETY: Wiarygodność; Pozytywny wpływ na SEO; Niski koszt / Brak kosztów.
WADY: Ograniczona kontrola) jest już w RAW. Po prawej duże zdjęcie – portret mężczyzny (przykład twarzy/influencera
w Online PR); dekoracyjne, brak danych do wyodrębnienia."""

MANUAL[121] = """Wykres kołowy: UDZIAŁ CYFROWYCH FORMATÓW REKLAMOWYCH w Polsce (suma = 100%):
- SEM:        29,2%
- Display:    25,5%
- Ogłoszenia: 20,3%
- Wideo:      19,2%
- DOOH:       2,7%
- Native:     1,7%
- Email:      0,7%
- Inne:       0,7%
Źródło: IAB (2025) Raport strategiczny, raportstrategiczny.iab.org.pl/wydatki-na-reklame-online/."""

MANUAL[128] = """Slajd końcowy. Tekst (już w RAW): „Dziękuję”, kontakt abianchi@wz.uw.edu.pl,
Dyżur: piątek 18:15–19:15 (Zoom). Nagłówek: Wydział Zarządzania, Uniwersytet Warszawski.
Logotypy akredytacji u dołu: EQUIS, AMBA, AACSB. Po prawej zdjęcie (dekoracyjne)."""

# ---- build ----
with io.open(F, encoding='utf-8') as fh:
    txt = fh.read()

# NOTE: the split pattern has a NESTED capture group (\d+), so re.split emits it
# as a separate element: [pre, header, number, body, header, number, body, ...].
# Reassemble as header+body and DROP the number element — joining everything would
# glue the slide number back onto each header line (the bug that doubled headers).
parts = re.split(r'(^## Slajd (\d+)\b.*$)', txt, flags=re.M)
OPIS = '### OPIS WIZUALNY / REKONSTRUKCJA'
MAN_HDR = '### MANUALNA TRANSKRYPCJA Z OBRAZU / SCREENSHOTA'

inserted = []
i = 1
while i < len(parts):
    num = int(parts[i + 1])
    body = parts[i + 2]
    if num in MANUAL:
        if MAN_HDR in body:
            print('SKIP (already has MANUAL):', num)
        elif OPIS not in body:
            print('WARN (no OPIS heading):', num)
        else:
            block = MAN_HDR + '\n\n```text\n' + MANUAL[num].strip() + '\n```\n\n'
            body = body.replace(OPIS, block + OPIS, 1)
            parts[i + 2] = body
            inserted.append(num)
    i += 3

out = parts[0]
i = 1
while i < len(parts):
    out += parts[i] + parts[i + 2]  # header + body; skip parts[i+1] (the number group)
    i += 3
with io.open(F, 'w', encoding='utf-8') as fh:
    fh.write(out)

print('INSERTED MANUAL sections for', len(inserted), 'slides:', inserted)
print('NEW file MANUAL count:', out.count(MAN_HDR))
