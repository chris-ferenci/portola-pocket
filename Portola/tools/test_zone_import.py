"""Regression checks for map edits that could strand players or break doors."""
import copy,json,unittest
from pathlib import Path
from import_figma_map import validate_world,navigation,dimensions,prepare
ROOT=Path(__file__).resolve().parents[1]
class ZoneImportTests(unittest.TestCase):
    def setUp(self):
        self.world=json.loads((ROOT/'references/zones-manifest.json').read_text())
        self.config=json.loads((ROOT/'figma-world.json').read_text())
    def test_all_zones_and_ten_directions_are_reachable(self):
        nav,doors=validate_world(self.world,self.config)
        self.assertEqual(len(nav),4);self.assertEqual(len(doors),10)
        self.assertEqual((nav['grounds']['width'],nav['grounds']['height']),(64,64))
        self.assertEqual((nav['warehouse']['width'],nav['warehouse']['height']),(40,32))
    def test_zone_dimensions_are_not_hardcoded_to_seed_size(self):
        self.world['zones'][0]['width']=520
        nav,_=validate_world(self.world,self.config)
        self.assertEqual(nav['grounds']['width'],65)
    def test_scene_area_limit_applies_even_with_valid_edge_lengths(self):
        z=copy.deepcopy(self.world['zones'][0]);z.update(width=2040,height=2040)
        with self.assertRaisesRegex(ValueError,'native scene limits'):dimensions(z)
    def test_figma_sync_preserves_the_onboarding_launch(self):
        plan=prepare(self.world,self.config,ROOT/'references/zones')
        self.assertEqual(plan['settings']['startSceneId'],'61502c47-6cb5-5120-a734-3e57aeec1879')
        self.assertEqual((plan['settings']['startX'],plan['settings']['startY']),(9,12))
    def test_missing_actor_is_rejected(self):
        self.world['zones'][0]['actors'].pop()
        with self.assertRaisesRegex(ValueError,'actor markers'):validate_world(self.world,self.config)
    def test_cross_zone_pairing_cannot_silently_change(self):
        self.world['zones'][0]['portals'][0]['pairId']='missing-room'
        with self.assertRaisesRegex(ValueError,'pairing identity'):validate_world(self.world,self.config)
    def test_blocked_spawn_is_rejected(self):
        self.world['zones'][0]['spawn'].update(x=96,y=336)
        with self.assertRaisesRegex(ValueError,'spawn is blocked'):validate_world(self.world,self.config)
    def test_door_arrival_cannot_retrigger_the_same_door(self):
        p=self.world['zones'][0]['portals'][0];p['arrival']={k:p[k] for k in ['x','y','width','height']}
        with self.assertRaisesRegex(ValueError,'transition loop'):validate_world(self.world,self.config)
    def test_off_grid_entrance_is_rejected(self):
        self.world['zones'][0]['portals'][0]['x']+=1
        with self.assertRaisesRegex(ValueError,'multiple of 8'):validate_world(self.world,self.config)
    def test_wrong_figma_frame_is_rejected(self):
        self.world['zones'][1]['mapNodeId']='other-map'
        with self.assertRaisesRegex(ValueError,'identity mismatch'):validate_world(self.world,self.config)
    def test_crowd_cannot_cover_a_stage_entrance(self):
        z=self.world['zones'][0]
        portal=next(p for p in z['portals'] if p['id']=='grounds-warehouse')
        z['solids'].append({k:portal[k] for k in ['x','y','width','height']}|{'owner':'Moved crowd'})
        with self.assertRaisesRegex(ValueError,'entrance is unreachable'):validate_world(self.world,self.config)
if __name__=='__main__':unittest.main()
