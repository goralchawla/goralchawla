"""Render the public GitHub calendar as an alpine relief in a standalone SVG."""
from datetime import date, timedelta
from html.parser import HTMLParser
from math import sqrt
from pathlib import Path
from random import Random
import re
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.totals, self.key = {}, {}, None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'td' and 'data-date' in values:
            self.cells[values['id']] = date.fromisoformat(values['data-date'])
        elif tag == 'tool-tip':
            self.key = values.get('for')

    def handle_data(self, data):
        if self.key and (match := re.match(r'(No|[0-9,]+) contributions? on ', data.strip())):
            self.totals[self.key] = int(match[1].replace(',', '').replace('No', '0'))

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.key = None

    def days(self):
        items = sorted((day, self.totals[key]) for key, day in self.cells.items())
        if not 364 <= len(items) <= 373 or any(
            b[0] - a[0] != timedelta(days=1) for a, b in zip(items, items[1:])
        ):
            raise ValueError('Public calendar incomplete. Keeping the previous graph.')
        return items


def render(days):
    rng = Random(23)
    start, end = days[0][0], days[-1][0]
    total = sum(n for _, n in days)
    active = sum(n > 0 for _, n in days)
    highest = max(n for _, n in days)
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 488" width="1200" height="488" role="img" aria-labelledby="title desc">
<title id="title">Contribution peaks · Goral Chawla</title>
<desc id="desc">{start} to {end}. {total} GitHub contributions on {active} days. Peak {highest} in a day. Each week forms one column and height follows the square root of the daily count.</desc>
<defs>
<linearGradient id="sky" x2="0" y2="200" gradientUnits="userSpaceOnUse">
  <stop stop-color="#e9e1d8"/><stop offset=".45" stop-color="#ffe5bf"/><stop offset="1" stop-color="#ffac74"/>
</linearGradient>
<radialGradient id="light"><stop stop-color="#fff6af"/><stop offset=".4" stop-color="#ffc078"/><stop offset="1" stop-color="#fa8572" stop-opacity="0"/></radialGradient>
<linearGradient id="rock" x2=".98" y2=".18"><stop stop-color="#91a8ac"/><stop offset=".58" stop-color="#536e83"/><stop offset="1" stop-color="#40596c"/></linearGradient>
<linearGradient id="mist" x2="0" y2="1">
  <stop stop-color="#ffebd5" stop-opacity="0"/><stop offset=".42" stop-color="#f6ead6" stop-opacity=".86"/><stop offset=".61" stop-color="#f6eedf"/><stop offset="1" stop-color="#fffaee"/>
</linearGradient>
<clipPath id="frame"><rect width="1200" height="488" rx="24"/></clipPath>
<style>text{{font-family:Arial,sans-serif;fill:#193748}}.month{{font-size:17px;fill:#324d59}}.label{{font-size:15px;letter-spacing:2px;fill:#9a4325;font-weight:bold}}.figure{{font-size:31px;font-weight:bold}}
@media (prefers-reduced-motion:no-preference){{.peak{{animation:rise .85s cubic-bezier(.22,.75,.21,1) both}}@keyframes rise{{from{{transform:scaleY(.04)}}to{{transform:scaleY(1)}}}}}}</style>
</defs><g clip-path="url(#frame)">
<rect width="1200" height="488" fill="url(#sky)"/>
<ellipse cx="741" cy="117" rx="497" ry="210" fill="url(#light)"/>
<circle cx="741" cy="107" r="57" fill="#fff8cd"/>
<g fill="#fff6da" opacity=".68">
  <path d="M402 56l118-10 16-6 64 4 29-1 74 9Z"/>
  <path d="M766 85l66-7 27-7 67 2 42 8Z"/>
  <path d="M26 148l125-11 68-1 61-10 110 16Z"/>
</g>
<g stroke="#384959" stroke-linecap="round" fill="none" stroke-width="2">
  <path d="M594 66q10-1 15 6 3-9 14-11"/>
  <path d="M628 49q7-1 11 4 3-6 10-7"/>
  <path d="M635 77q5-2 9 3 3-6 9-6"/>
</g>''']
    add = out.append
    # Jagged silhouettes use the same seed on each update so only activity moves.
    def ridge(anchors, fill, roughness):
        pts = []
        for (x,y),(xx,yy) in zip(anchors, anchors[1:]):
            for i in range(x,xx,5):
                pts.append(f'{i},{round(y+(yy-y)*(i-x)/(xx-x)+rng.uniform(-roughness,roughness))}')
        add(f'<polygon points="0,488 {" ".join(pts)} 1200,{anchors[-1][1]} 1200,488" fill="{fill}"/>')

    ridge([(0,154),(110,195),(355,136),(484,166),(594,103),(678,146),(734,128),(780,139),(860,88),(1055,128),(1200,67)],'#de9176',3)
    ridge([(0,139),(150,180),(246,162),(350,189),(459,144),(495,152),(560,93),(640,158),(716,184),(795,153),(875,118),(968,47),(1025,99),(1120,30),(1200,94)],'url(#rock)',4)
    for x,y in [(459,144),(560,93),(968,47),(1120,30)]:
        sign = 1 if x<741 else -1
        add(f'<path transform="translate({x} {y}) scale({sign} 1)" fill="#ffbf89" d="M0 -2l12 13 9 4 9 18 16 14 -28 -14 -7 -11 2 8 -14 -14 6 2Z"/>')
        add(f'<path transform="translate({x} {y}) scale({sign} 1)" fill="#aac2ca" d="M0 1l-17 19 -12 6 -27 29 28 -17 19 -20 -2 8Z"/>')
    ridge([(0,177),(115,210),(220,192),(350,225),(450,181),(630,228),(780,171),(895,167),(995,119),(1200,91)],'#3d6774',3)
    forest = [(0,197),(165,235),(305,209),(410,246),(570,222),(680,229),(850,181),(1030,177),(1200,140)]
    ridge(forest,'#235361',2)
    for i in range(155):
        x=rng.randrange(1200)
        y=next(a+(b-a)*(x-left)/(right-left) for (left,a),(right,b)
               in zip(forest,forest[1:]) if left <= x < right)
        y=round(y)+rng.randrange(3,15)
        h=rng.randrange(10,49)
        add(f'<path transform="translate({x} {y}) scale({h/40:.2f})" d="M0 -40L-6 -23H-3L-9 -12H-5L-12 1H12L5 -12H9L3 -23H6Z" fill="#235361"/>')
    add('''<rect y="118" width="1200" height="370" fill="url(#mist)"/>
<g fill="none" stroke="#b28a5c" opacity=".14">''')
    for i in range(14):
        add(f'<path transform="translate({i*14} {i*6})" d="M615 506C776 486 724 372 904 390S1021 283 1228 274"/>')
    add('''</g><text class="label" x="47" y="45">GITHUB  /  ACTIVITY</text>
<text x="44" y="106" style="font:italic 56px Georgia,serif;letter-spacing:-2px">Contribution peaks</text>''')
    # Oblique projection. Draw rear rows first, then the near faces.
    origin = start-timedelta(days=(start.weekday()+1)%7)
    step = 1025 / ((end-origin).days//7+1)
    months = {}
    palette = [
        (0, '0',   '#d6e3de','#adc3bf','#93aba9'),
        (1, '1–2', '#70c1b4','#267a79','#20515f'),
        (3, '3–9', '#ffbf76','#d56c3f','#974030'),
        (10,'10+', '#ffe29e','#fa873c','#ad442c'),
    ]
    for day,count in sorted(days,key=lambda pair:((pair[0].weekday()+1)%7, -pair[0].toordinal())):
        week,row=divmod((day-origin).days,7)
        x=43+week*step+row*11
        y=297-week*1.73+row*12
        if day.day==1:
            months[day]=week
        h=3 if not count else 10+sqrt(count/max(1,highest))*106
        _,_,top,front,left_face = next(item for item in reversed(palette) if count >= item[0])
        w=step-1.5
        add(f'<g transform="translate({x:.1f} {y:.1f})"><title>{day} · {count}</title>')
        if count:
            add(f'<g class="peak" style="animation-delay:{week*9}ms">')
        add(f'<path fill="{left_face}" d="M0 0l10 11v{-h:.1f}l-10 -11Z"/>')
        add(f'<path fill="{front}" d="M10 11l{w:.1f} -1.6v{-h:.1f}l-{w:.1f} 1.6Z"/>')
        add(f'<path fill="{top}" d="M0 {-h:.1f}l{w:.1f} -1.6 10 11 -{w:.1f} 1.6Z"/>')
        add('</g></g>' if count else '</g>')
    for day,week in sorted(months.items()):
        add(f'<text class="month" x="{120+week*step:.0f}" y="{408-week*1.73:.0f}" text-anchor="middle">{day:%b}</text>')
    add('<text x="880" y="398" text-anchor="end" class="month">Per day</text>')
    for i,(_,label,top,front,left_face) in enumerate(palette):
        add(f'<g transform="translate({900+i*66} 382)">'
            f'<path fill="{top}" d="M0 4L8 0L16 4L8 8Z"/>'
            f'<path fill="{left_face}" d="M0 4L8 8V17L0 13Z"/>'
            f'<path fill="{front}" d="M8 8L16 4V13L8 17Z"/>'
            f'<text class="month" x="22" y="16">{label}</text></g>')
    add('<path d="M44 423H1156" stroke="#cebfaa"/>')
    for x,n,label,offset in [(44,total,'CONTRIBUTIONS',16),(395,active,'ACTIVE DAYS',16),(697,highest,'BEST DAY',16)]:
        add(f'<text x="{x}" y="464" class="figure">{n:,}</text><text x="{x+len(f"{n:,}")*18+offset}" y="461" class="label">{label}</text>')
    add(f'<text class="month" x="1156" text-anchor="end" y="461">{start:%b %Y} – {end:%b %Y}</text></g></svg>')
    return '\n'.join(out)+'\n'


if __name__ == '__main__':
    request = Request('https://github.com/users/goralchawla/contributions',
                      headers={'User-Agent':'GoralChawla-Profile','Accept-Language':'en-US'})
    calendar = Calendar()
    with urlopen(request, timeout=25) as response:
        calendar.feed(response.read().decode())
    Path('assets/peaks.svg').write_text(render(calendar.days()), encoding='utf-8')
