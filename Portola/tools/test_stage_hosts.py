"""Regression checks for paired doors, optional DJ progress and isolated LEDs."""
import copy,json,unittest
from pathlib import Path
from import_figma_map import validate_world,prepare,cells,rect
from stage_hosts import walk
ROOT=Path(__file__).resolve().parents[1]
class StageHostsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world=json.loads((ROOT/'references/zones-manifest.json').read_text())
        cls.cfg=json.loads((ROOT/'figma-world.json').read_text())
    def test_north_doors_land_inside_north_wall(self):
        for zone in ['warehouse','ship']:
            z=next(z for z in self.world['zones'] if z['id']==zone)
            p=next(p for p in z['portals'] if 'north' in p['id'])
            self.assertEqual(p['y']//8,2)
            self.assertEqual(p['arrival']['y']//8,5)
            self.assertEqual(p['direction'],'down')
    def test_west_doors_have_matching_arrival_height(self):
        for zone in ['ship','despacio']:
            z=next(z for z in self.world['zones'] if z['id']==zone)
            p=next(p for p in z['portals'] if 'north' not in p['id'])
            self.assertEqual(p['x']//8,1)
            self.assertEqual(p['arrival']['x']//8,4)
            self.assertEqual(p['y'],p['arrival']['y'])
            self.assertEqual(p['direction'],'right')
    def test_moved_lights_cannot_cover_a_dj(self):
        w=copy.deepcopy(self.world);z=w['zones'][0]
        z['lights'][0].update({k:z['actors'][0][k] for k in ['x','y','width','height']})
        with self.assertRaisesRegex(ValueError,'light panel overlaps'):validate_world(w,self.cfg)
    def test_palette_five_covers_only_led_panels(self):
        plan=prepare(self.world,self.cfg,ROOT/'references/zones')
        for z,p in zip(self.world['zones'],plan['zones']):
            expected=set().union(*(cells(rect(l,'light',p['width'],p['height'])) for l in z['lights']))
            actual=set().union(*(cells((e['x'],e['y'],e['width'],e['height'])) for e in p['paletteEdits'] if e['slot']==5))
            self.assertEqual(actual,expected)
    def test_each_host_is_reachable_and_uses_a_unique_memory(self):
        nav,_=validate_world(self.world,self.cfg)
        self.assertEqual(len(self.cfg['stageHosts']),5)
        self.assertEqual(len({s['metVariable'] for s in self.cfg['stageHosts']}),5)
        for s in self.cfg['stageHosts']:
            self.assertIn(s['actorId'],[a['id'] for a,r in nav[s['zone']]['actors']])
    def test_native_timer_never_recolors_floor_or_ui(self):
        for z in self.cfg['zones']:
            scene=json.loads((ROOT/z['scenePath']).read_text())
            timers=[e for e in walk(scene['script']) if e['command']=='EVENT_SET_TIMER_SCRIPT']
            self.assertEqual(len(timers),1)
            self.assertEqual(timers[0]['args']['timer'],4)
            self.assertGreaterEqual(timers[0]['args']['frames'],32)
            for e in walk(scene['script']):
                if e['command']=='EVENT_PALETTE_SET_BACKGROUND':
                    self.assertTrue(all(e['args']['palette'+str(i)]=='keep' for i in range(8) if i!=5))
    def test_launch_and_looks_stop_the_light_timer(self):
        for p in (ROOT/'project/scenes').glob('*/scene.gbsres'):
            s=json.loads(p.read_text())
            if s['id'] in [self.cfg['launch']['startSceneId'],*self.cfg['avatarSelectionSceneIds']]:
                self.assertTrue(any(e['command']=='EVENT_TIMER_DISABLE' and e['args']['timer']==4 for e in s['script']))
if __name__=='__main__':unittest.main()
