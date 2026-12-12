"""Add a briefing to the podcast feed.

    python publish_episode.py SITE_DIR
SITE_DIR holds edition.json and briefing.mp3 (made by make_edition.py).
Copies the audio into episodes/, rewrites feed.xml, and keeps the newest 14 episodes.
"""
import email.utils, html, json, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://happytrails299.github.io/morning-briefing-k7q3x/"
KEEP = 14
root = Path(__file__).parent
eps = root / "episodes"
eps.mkdir(exist_ok=True)

site = Path(sys.argv[1])
d = json.loads((site / "edition.json").read_text())
stamp = datetime.now(timezone.utc)
slug = stamp.strftime("%Y-%m-%d-%H%M")
shutil.copy(site / "briefing.mp3", eps / f"{slug}.mp3")
secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                             str(eps / f"{slug}.mp3")], capture_output=True, text=True, check=True).stdout)
headlines = [it["h"] for s in d["sections"] for it in s["items"]]
notes = [d["intro"], ""] + [f"- {it['h']} ({it['s']}): {it['u']}" for s in d["sections"] for it in s["items"]] + ["", d["todo"]]
(eps / f"{slug}.json").write_text(json.dumps({
    "title": f"{d['date']}: {headlines[0] if headlines else 'Morning AI briefing'}",
    "notes": "\n".join(notes), "date": email.utils.format_datetime(stamp), "secs": int(secs),
}, indent=1))

# keep the newest KEEP episodes
items = sorted(eps.glob("*.json"), reverse=True)
for old in items[KEEP:]:
    old.unlink(); old.with_suffix(".mp3").unlink(missing_ok=True)
items = items[:KEEP]

def e(s): return html.escape(s, quote=True)
entries = []
for j in items:
    m = json.loads(j.read_text()); mp3 = j.with_suffix(".mp3")
    url = BASE + "episodes/" + mp3.name
    entries.append(f"""  <item>
   <title>{e(m['title'])}</title>
   <description>{e(m['notes'])}</description>
   <pubDate>{m['date']}</pubDate>
   <guid isPermaLink="false">{e(mp3.stem)}</guid>
   <enclosure url="{url}" length="{mp3.stat().st_size}" type="audio/mpeg"/>
   <itunes:duration>{m['secs']}</itunes:duration>
   <itunes:explicit>false</itunes:explicit>
  </item>""")
(root / "feed.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
 <channel>
  <title>Morning AI briefing</title>
  <link>{BASE}</link>
  <description>A private daily AI briefing: what matters, why, and what to do.</description>
  <language>en-us</language>
  <itunes:author>Morning AI briefing</itunes:author>
  <itunes:image href="{BASE}cover.png"/>
  <itunes:block>Yes</itunes:block>
  <itunes:explicit>false</itunes:explicit>
  <itunes:category text="News"><itunes:category text="Tech News"/></itunes:category>
{chr(10).join(entries)}
 </channel>
</rss>
""")
print(f"published {slug}: {secs/60:.1f} min; {len(items)} episodes in feed")
