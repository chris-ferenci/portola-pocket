"""Package the official GB Studio web export with the public play page."""
import argparse
import hashlib
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('src', 'href') and value:
                if not urlsplit(value).scheme and not value.startswith(('#', '//')):
                    self.paths.append(value.split('?')[0])


def prepare(output, revision):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', revision):
        raise ValueError('Invalid source revision')
    game = output / 'game'
    config = json.loads((game / 'gbstudio.json').read_text())
    rom_path = game / config['rom']
    rom = rom_path.read_bytes()
    if len(rom) < 32768 or len(rom) % 16384:
        raise ValueError('Missing or invalid cartridge size')
    checksum = 0
    for byte in rom[0x134:0x14d]:
        checksum = (checksum - byte - 1) & 255
    if checksum != rom[0x14d]:
        raise ValueError('Cartridge header checksum failed')
    source = Path(__file__).resolve().parents[1] / 'web'
    for path in source.iterdir():
        if path.is_file():
            shutil.copy2(path, output / path.name)
    # A new directory makes every ROM/runtime URL unique to this source commit.
    # This also prevents a cached engine from being paired with a newer ROM.
    release = output / f'game-{revision}'
    game.rename(release)
    game = release
    index = output / 'index.html'
    html = index.read_text()
    html = html.replace('data-src="game/index.html"', f'data-src="{game.name}/index.html"')
    html = html.replace('href="style.css"', f'href="style.css?v={revision}"')
    html = html.replace('src="player.js"', f'src="player.js?v={revision}"')
    index.write_text(html)
    (output / '.nojekyll').touch()
    (output / 'build.json').write_text(json.dumps({
        'revision': revision,
        'compiler': 'GB Studio 4.3.3',
        'romSha256': hashlib.sha256(rom).hexdigest(),
        'romSizeBytes': len(rom),
    }, indent=2) + '\n')
    for html in [output / 'index.html', game / 'index.html']:
        parser = Assets()
        parser.feed(html.read_text())
        for asset in parser.paths:
            target = (html.parent / asset).resolve()
            if target.is_dir():
                target = target / 'index.html'
            if not target.is_relative_to(output.resolve()) or not target.is_file():
                raise ValueError(f'Broken local asset in {html}: {asset}')
    print(f'Playable site ready: {revision}, {len(rom)}-byte ROM')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--revision', required=True)
    args = parser.parse_args()
    prepare(args.output, args.revision)
