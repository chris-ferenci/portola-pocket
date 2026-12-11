"""Check the earned-currency ledger and detailed avatar integration."""
import json,unittest
from pathlib import Path
from PIL import Image
from player_progress import REWARDS,strip_owned,hud,MARK
from player_art import uid,SKINS,OUTFITS
from player_simple_art import sprite_id
ROOT=Path(__file__).resolve().parents[1]
def actors():
    cfg=json.loads((ROOT/'figma-world.json').read_text())
    return {a['name']:a for z in cfg['zones'] for p in (ROOT/z['scenePath']).parent.joinpath('actors').glob('*.gbsres') for a in [json.loads(p.read_text())]}
class VM:
    """Small arithmetic/branch model; gameplay rendering is checked in emulator."""
    def __init__(self,choices=None):self.v={};self.choices=choices or {}
    def value(self,x):
        if x['type']=='number':return x['value']
        if x['type']=='variable':return self.v.get(str(int(x['value'])),0)
        if x['type']=='eq':return self.value(x['valueA'])==self.value(x['valueB'])
        raise ValueError(x)
    def run(self,events):
        for e in events:
            a=e.get('args',{});cmd=e['command']
            if cmd=='EVENT_SET_VALUE':self.v[a['variable']]=self.value(a['value'])
            elif cmd=='EVENT_VARIABLE_MATH':
                k=a['vectorX'];n=a['value'];old=self.v.get(k,0)
                self.v[k]={'add':lambda:old+n,'sub':lambda:old-n,'mod':lambda:old%n}[a['operation']]()
            elif cmd=='EVENT_MENU':self.v[a['variable']]=self.choices.get(a['variable'],0)
            elif cmd=='EVENT_IF':self.run(e['children']['true' if self.value(a['condition']) else 'false'])
class PlayerProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.actors=actors()
    def test_board_and_dj_share_a_single_stamp_reward(self):
        vm=VM({'62':1})
        vm.run(self.actors['Pier Stage set times']['script']);self.assertEqual(vm.v['90'],10)
        vm.run(self.actors['DJ Tide']['script']);self.assertEqual(vm.v['90'],15)
        vm.run(self.actors['Pier Stage set times']['script']);vm.run(self.actors['DJ Tide']['script'])
        self.assertEqual(vm.v['90'],15)
    def test_explorer_and_discoveries_pay_once(self):
        vm=VM()
        for name in ['Gate host','Pier Stage set times','Food directory']:vm.run(self.actors[name]['script'])
        self.assertEqual(vm.v['90'],40);self.assertEqual(vm.v['53'],1)
        for name in ['Gate host','Pier Stage set times','Food directory']:vm.run(self.actors[name]['script'])
        self.assertEqual(vm.v['90'],40)
    def test_all_djs_badge_is_optional_and_rewards_once(self):
        vm=VM({'62':0})
        names=['DJ Tide','DJ Gantry','DJ Rivet','DJ Buoy','DJ Orbit']
        for name in names:vm.run(self.actors[name]['script'])
        self.assertEqual(vm.v['75'],1);self.assertEqual(vm.v['90'],50)
        for name in reversed(names):vm.run(self.actors[name]['script'])
        self.assertEqual(vm.v['90'],50)
    def test_secret_reward_cannot_be_farmed(self):
        vm=VM();script=self.actors['Disco raccoon']['script']
        vm.run(script);vm.run(script);self.assertEqual(vm.v['90'],25)
    def test_receipts_are_unique_and_finite(self):
        self.assertEqual(len(set(v[0] for v in REWARDS.values())),len(REWARDS))
        self.assertEqual(sum(v[1] for v in REWARDS.values()),180)
    def test_native_sprite_and_portrait_shades_are_mapped_separately(self):
        palettes={p['id']:p for f in (ROOT/'project/palettes').glob('*.gbsres') for p in [json.loads(f.read_text())]}
        for family,values in [('skin',SKINS),('outfit',OUTFITS)]:
            for i,(name,colors) in enumerate(values):
                portrait=palettes[uid(f'palette/{family}/{i}')]['colors']
                sprite=palettes[uid(f'palette/{family}-sprite/{i}')]['colors']
                self.assertEqual([sprite[0],sprite[1],sprite[3]],[portrait[1],portrait[2],portrait[3]])
    def test_smaller_sprite_keeps_customization_and_same_feet(self):
        for style in ['cap','crop','bob']:
            p=ROOT/f'assets/sprites/pocket_{style}_v3.png'
            s=json.loads(p.with_suffix('.png.gbsres').read_text())
            self.assertEqual((s['canvasWidth'],s['canvasHeight']),(16,16))
            self.assertEqual((s['boundsX'],s['boundsY'],s['boundsWidth'],s['boundsHeight']),(0,0,16,8))
            with Image.open(p) as image:self.assertEqual(image.size,(144,32))
            for a in s['states'][0]['animations']:
                for f in a['frames']:
                    self.assertLessEqual(len(f['tiles']),4)
                    self.assertTrue(all(t['paletteIndex'] in [1,2] for t in f['tiles']))
    def test_style_booth_and_dancers_keep_the_detailed_player(self):
        allowed={sprite_id(style) for style in ['cap','crop','bob']}
        def walk(es):
            for e in es:
                yield e
                for branch in e.get('children',{}).values():yield from walk(branch)
        for actor in self.actors.values():
            for e in walk(actor['script']):
                if e['command']=='EVENT_ACTOR_SET_SPRITE' and e['args'].get('actorId')=='player':self.assertIn(e['args']['spriteSheetId'],allowed)
    def test_hud_has_all_stamp_flags_and_live_wallet(self):
        def walk(es):
            for e in es:
                yield e
                for branch in e.get('children',{}).values():yield from walk(branch)
        es=list(walk(hud()));flags={e['args']['condition']['valueA']['value'] for e in es if e['command']=='EVENT_IF'}
        self.assertEqual(flags,{'10','11','12','13','14'})
        self.assertIn('$0090$ RB',[e['args']['text'] for e in es if e['command']=='EVENT_TEXT_DRAW'])
    def test_rebuilding_can_strip_only_owned_progress_events(self):
        for a in self.actors.values():
            original=strip_owned(a['script'])
            self.assertTrue(original)
            self.assertFalse(any(e.get('args',{}).get(MARK) for e in original))
            self.assertEqual(strip_owned(original),original)
if __name__=='__main__':unittest.main()
