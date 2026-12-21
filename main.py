import os
import time
from fastapi import FastAPI, Query
import httpx

app = FastAPI(title="NewspitchGlobal", version="2.0.0")

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")

# ==============================================================================
# 1. 4 MAJOR LOCAL CHANNELS (Ethiopia / Oromia)
# ==============================================================================
ETHIOPIA_OROMIA_CHANNELS = [
    {"name": "OBN (Oromia Broadcasting Network)", "query": "OBN Oromia live", "region": "Ethiopia", "category": "news"},
    {"name": "EBC (Ethiopian Broadcasting Corporation)", "query": "EBC Ethiopia live", "region": "Ethiopia", "category": "news"},
    {"name": "Fana Broadcasting Corporate", "query": "Fana Television live", "region": "Ethiopia", "category": "news"},
    {"name": "Walta TV", "query": "Walta TV Ethiopia live", "region": "Ethiopia", "category": "news"},
]

# ==============================================================================
# 2. 2 CHANNELS EACH FROM 70 COUNTRIES WORLDWIDE (140 Channels)
# ==============================================================================
WORLD_COUNTRIES_2_EACH = [
    # North America
    {"name": "CNN", "query": "CNN live news", "region": "USA", "category": "news"},
    {"name": "NBC News", "query": "NBC News live", "region": "USA", "category": "news"},
    {"name": "CBC News", "query": "CBC News live", "region": "Canada", "category": "news"},
    {"name": "CTV News", "query": "CTV News live", "region": "Canada", "category": "news"},
    {"name": "N+ Foro TV", "query": "Foro TV en vivo", "region": "Mexico", "category": "news"},
    {"name": "Milenio", "query": "Milenio noticias en vivo", "region": "Mexico", "category": "news"},

    # South America
    {"name": "GloboNews", "query": "GloboNews ao vivo", "region": "Brazil", "category": "news"},
    {"name": "Band Jornalismo", "query": "Band Jornalismo ao vivo", "region": "Brazil", "category": "news"},
    {"name": "TN Todo Noticias", "query": "TN en vivo", "region": "Argentina", "category": "news"},
    {"name": "C5N", "query": "C5N en vivo", "region": "Argentina", "category": "news"},
    {"name": "Noticias Caracol", "query": "Noticias Caracol en vivo", "region": "Colombia", "category": "news"},
    {"name": "Canal RCN", "query": "Noticias RCN en vivo", "region": "Colombia", "category": "news"},
    {"name": "24 Horas TVN", "query": "24 Horas Chile en vivo", "region": "Chile", "category": "news"},
    {"name": "Mega Noticias", "query": "Meganoticias en vivo", "region": "Chile", "category": "news"},
    {"name": "Latina Noticias", "query": "Latina Noticias en vivo", "region": "Peru", "category": "news"},
    {"name": "Canal N", "query": "Canal N en vivo", "region": "Peru", "category": "news"},

    # Europe
    {"name": "BBC News", "query": "BBC News live", "region": "UK", "category": "news"},
    {"name": "Sky News", "query": "Sky News live", "region": "UK", "category": "news"},
    {"name": "France 24 English", "query": "France 24 English live", "region": "France", "category": "news"},
    {"name": "BFMTV", "query": "BFMTV en direct", "region": "France", "category": "news"},
    {"name": "DW News", "query": "DW News live", "region": "Germany", "category": "news"},
    {"name": "Welt Nachrichtensender", "query": "WELT Nachrichtensender live", "region": "Germany", "category": "news"},
    {"name": "Rai News 24", "query": "Rai News 24 diretta", "region": "Italy", "category": "news"},
    {"name": "Sky TG24", "query": "Sky TG24 diretta", "region": "Italy", "category": "news"},
    {"name": "RTVE Noticias", "query": "RTVE Noticias en directo", "region": "Spain", "category": "news"},
    {"name": "Antena 3 Noticias", "query": "Antena 3 Noticias en directo", "region": "Spain", "category": "news"},
    {"name": "RTP Notícias", "query": "RTP Notícias em direto", "region": "Portugal", "category": "news"},
    {"name": "SIC Notícias", "query": "SIC Notícias em direto", "region": "Portugal", "category": "news"},
    {"name": "NOS Nieuws", "query": "NOS Nieuws live", "region": "Netherlands", "category": "news"},
    {"name": "RTL Nieuws", "query": "RTL Nieuws live", "region": "Netherlands", "category": "news"},
    {"name": "VRT NWS", "query": "VRT NWS live", "region": "Belgium", "category": "news"},
    {"name": "RTBF Info", "query": "RTBF Info direct", "region": "Belgium", "category": "news"},
    {"name": "SRF News", "query": "SRF News live", "region": "Switzerland", "category": "news"},
    {"name": "RTS Info", "query": "RTS Info direct", "region": "Switzerland", "category": "news"},
    {"name": "ORF News", "query": "ORF News live", "region": "Austria", "category": "news"},
    {"name": "ServusTV Nachrichten", "query": "ServusTV Nachrichten live", "region": "Austria", "category": "news"},
    {"name": "SVT Nyheter", "query": "SVT Nyheter live", "region": "Sweden", "category": "news"},
    {"name": "TV4 Nyheterna", "query": "TV4 Nyheterna live", "region": "Sweden", "category": "news"},
    {"name": "NRK Nyheter", "query": "NRK Nyheter direkte", "region": "Norway", "category": "news"},
    {"name": "TV 2 Nyheter", "query": "TV 2 Nyheter direkte", "region": "Norway", "category": "news"},
    {"name": "DR Nyheder", "query": "DR Nyheder live", "region": "Denmark", "category": "news"},
    {"name": "TV 2 News Denmark", "query": "TV 2 News Denmark live", "region": "Denmark", "category": "news"},
    {"name": "Yle Uutiset", "query": "Yle Uutiset suora", "region": "Finland", "category": "news"},
    {"name": "MTV Uutiset", "query": "MTV Uutiset live", "region": "Finland", "category": "news"},
    {"name": "TVN24", "query": "TVN24 na żywo", "region": "Poland", "category": "news"},
    {"name": "Polsat News", "query": "Polsat News na żywo", "region": "Poland", "category": "news"},
    {"name": "Digi24", "query": "Digi24 live", "region": "Romania", "category": "news"},
    {"name": "Pro TV Știrile", "query": "Stirile Pro TV live", "region": "Romania", "category": "news"},
    {"name": "ERT News", "query": "ERT News live", "region": "Greece", "category": "news"},
    {"name": "SKAI TV", "query": "SKAI TV live", "region": "Greece", "category": "news"},
    {"name": "TRT World", "query": "TRT World live", "region": "Turkey", "category": "news"},
    {"name": "CNN Türk", "query": "CNN Türk canlı yayın", "region": "Turkey", "category": "news"},
    {"name": "Suspilne News", "query": "Суспільне Новини наживо", "region": "Ukraine", "category": "news"},
    {"name": "24 Канал", "query": "24 Канал онлайн", "region": "Ukraine", "category": "news"},
    {"name": "RTÉ News", "query": "RTE News live", "region": "Ireland", "category": "news"},
    {"name": "Virgin Media News", "query": "Virgin Media News Ireland live", "region": "Ireland", "category": "news"},

    # Africa (2 each from major African nations)
    {"name": "Citizen TV Kenya", "query": "Citizen TV Kenya live", "region": "Kenya", "category": "news"},
    {"name": "NTV Kenya", "query": "NTV Kenya live", "region": "Kenya", "category": "news"},
    {"name": "Channels Television", "query": "Channels TV live", "region": "Nigeria", "category": "news"},
    {"name": "Arise News", "query": "Arise News live", "region": "Nigeria", "category": "news"},
    {"name": "SABC News", "query": "SABC News live", "region": "South Africa", "category": "news"},
    {"name": "eNCA", "query": "eNCA live", "region": "South Africa", "category": "news"},
    {"name": "Al Qahera News", "query": "Al Qahera News live", "region": "Egypt", "category": "news"},
    {"name": "Extra News", "query": "Extra News Egypt live", "region": "Egypt", "category": "news"},
    {"name": "JoyNews", "query": "JoyNews Ghana live", "region": "Ghana", "category": "news"},
    {"name": "CitiTube", "query": "Citi Newsroom Ghana live", "region": "Ghana", "category": "news"},
    {"name": "NTV Uganda", "query": "NTV Uganda live", "region": "Uganda", "category": "news"},
    {"name": "NBS Television", "query": "NBS TV Uganda live", "region": "Uganda", "category": "news"},
    {"name": "Azam TV", "query": "Azam TV Tanzania live", "region": "Tanzania", "category": "news"},
    {"name": "Millard Ayo", "query": "Millard Ayo live", "region": "Tanzania", "category": "news"},
    {"name": "RBA Rwanda", "query": "Rwanda TV live", "region": "Rwanda", "category": "news"},
    {"name": "IGIHE TV", "query": "IGIHE TV Rwanda live", "region": "Rwanda", "category": "news"},
    {"name": "SNRT News", "query": "2M Maroc live", "region": "Morocco", "category": "news"},
    {"name": "Medi1TV", "query": "Medi1TV live", "region": "Morocco", "category": "news"},
    {"name": "Ennahar TV", "query": "Ennahar TV live", "region": "Algeria", "category": "news"},
    {"name": "Echorouk News", "query": "Echorouk News live", "region": "Algeria", "category": "news"},
    {"name": "SNTV Somalia", "query": "SNTV Somalia live", "region": "Somalia", "category": "news"},
    {"name": "Universal Somali TV", "query": "Universal Somali TV live", "region": "Somalia", "category": "news"},
    {"name": "Al Hadath Sudan", "query": "Sudan TV live", "region": "Sudan", "category": "news"},
    {"name": "Blue Nile Channel", "query": "Blue Nile TV Sudan live", "region": "Sudan", "category": "news"},
    {"name": "RTS1 Sénégal", "query": "RTS1 Senegal direct", "region": "Senegal", "category": "news"},
    {"name": "TFM Sénégal", "query": "TFM Senegal direct", "region": "Senegal", "category": "news"},
    {"name": "RTI 1", "query": "RTI 1 Cote d'Ivoire direct", "region": "Ivory Coast", "category": "news"},
    {"name": "NCI", "query": "NCI Cote d'Ivoire direct", "region": "Ivory Coast", "category": "news"},
    {"name": "CRTV", "query": "CRTV Cameroon live", "region": "Cameroon", "category": "news"},
    {"name": "Equinoxe TV", "query": "Equinoxe TV Cameroon live", "region": "Cameroon", "category": "news"},

    # Middle East & Asia
    {"name": "Al Jazeera English", "query": "Al Jazeera English live", "region": "Qatar", "category": "news"},
    {"name": "Al Jazeera Arabic", "query": "Al Jazeera live", "region": "Qatar", "category": "news"},
    {"name": "Al Arabiya", "query": "Al Arabiya live", "region": "Saudi Arabia", "category": "news"},
    {"name": "Al Ekhbariya", "query": "Al Ekhbariya live", "region": "Saudi Arabia", "category": "news"},
    {"name": "Sky News Arabia", "query": "Sky News Arabia live", "region": "UAE", "category": "news"},
    {"name": "Al Aan TV", "query": "Dubai TV live news", "region": "UAE", "category": "news"},
    {"name": "i24NEWS English", "query": "i24NEWS English live", "region": "Israel", "category": "news"},
    {"name": "KAN 11", "query": "KAN 11 live", "region": "Israel", "category": "news"},
    {"name": "WION", "query": "WION live", "region": "India", "category": "news"},
    {"name": "NDTV 24x7", "query": "NDTV 24x7 live", "region": "India", "category": "news"},
{"name": "Geo News", "query": "Geo News live", "region": "PK", "category": "news"},]
@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/live-videos")
def live_videos(category: str | None = None, region: str | None = None):
    return {
        "channels": ETHIOPIA_OROMIA_CHANNELS + WORLD_COUNTRIES_2_EACH,
        "filters": {"category": category, "region": region},
    }
