"""Hosts whose robots file, read on December 28, 2026, closes the site to Claude by name. No new call goes to them. Copies already on disk may still be read, with their own age.
To allow one again, its owner's rules must change, or the user must have its written permission."""
HOLD={'api.jolpi.ca':'Jolpica Formula 1 results','api-web.nhle.com':'NHL web feed','api.nhle.com':'NHL statistics reports','www.ncaa.com':'NCAA.com pages','barttorvik.com':'Bart Torvik','www.nba.com':'NBA.com pages','api.opendota.com':'OpenDota','www.opendota.com':'OpenDota','www.football-data.co.uk':'football-data.co.uk','kenpom.com':'KenPom','www.espn.com':'ESPN web pages'}
class Held(OSError): pass
def held(url):
    import re; m=re.match(r'https?://([^/]+)',url); return bool(m) and m[1].lower() in HOLD
