"""Execute the actual native battle event tree to verify outcomes and rewards."""
import json,unittest,struct
from pathlib import Path
from PIL import Image
from test_player_progress import VM
from dance_battle import DESPACIO,SCENE,ENCOUNTER,OPPONENT,intro_slide,action
from battle_audio import MUSIC as BATTLE_MUSIC
ROOT=Path(__file__).resolve().parents[1]
class SceneChange(Exception):
    def __init__(self,args):self.destination=args
class BattleVM(VM):
    def __init__(self,moves):
        super().__init__();self.moves=iter(moves)
        # Manual challenges start after the existing DJ greeting/reward.
        self.v.update({'130':14,'131':7,'74':1,'110':1});self.rounds=0
        self.positions={};self.position_history=[];self.music=[];self.frames=0
    def value(self,x):
        if x['type'] in ['lt','lte','gt','gte']:
            a,b=self.value(x['valueA']),self.value(x['valueB'])
            return {'lt':a<b,'lte':a<=b,'gt':a>b,'gte':a>=b}[x['type']]
        return super().value(x)
    def run(self,events):
        for e in events:
            a=e.get('args',{});cmd=e['command']
            if cmd=='EVENT_MENU' and a['variable']=='124':self.v['124']=next(self.moves,4)
            elif cmd=='EVENT_LOOP':
                for _ in range(30):self.rounds+=1;self.run(e['children']['true'])
                raise AssertionError('Battle did not terminate')
            elif cmd=='EVENT_SWITCH_SCENE':raise SceneChange(a)
            elif cmd=='EVENT_ACTOR_SET_POSITION':
                p=(self.value(a['x']),self.value(a['y']));self.positions[a['actorId']]=p;self.position_history.append((a['actorId'],p))
            elif cmd=='EVENT_WAIT':self.frames+=self.value(a['frames'])
            elif cmd=='EVENT_MUSIC_PLAY':self.music.append(a['musicId'])
            elif cmd=='EVENT_MUSIC_STOP':self.music.append('stop')
            elif cmd=='EVENT_VARIABLE_MATH':
                super().run([e])
                if a.get('clamp'):self.v[a['vectorX']]=max(0,min(255,self.v[a['vectorX']]))
            else:super().run([e])
class DanceBattleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.script=json.loads((ROOT/'project/scenes/despacio_dance_battle/scene.gbsres').read_text())['script']
    def play(self,vm):
        with self.assertRaises(SceneChange) as c:vm.run(self.script)
        self.assertEqual(c.exception.destination['sceneId'],DESPACIO)
        self.assertEqual(c.exception.destination['x'],{'type':'variable','value':'130'})
        self.assertEqual(c.exception.destination['y'],{'type':'variable','value':'131'})
    def test_counter_moves_win_and_pay_first_bonus_once(self):
        vm=BattleVM([2,2,1,1]);self.play(vm)
        self.assertEqual(vm.v['126'],1);self.assertEqual(vm.v['90'],25)
        vm.moves=iter([2,2,1,1]);self.play(vm);self.assertEqual(vm.v['90'],25)
    def test_ignoring_cues_can_lose_without_losing_bucks(self):
        vm=BattleVM([1]*8);vm.v['90']=35;self.play(vm)
        self.assertEqual(vm.v['120'],0);self.assertEqual(vm.v['90'],35);self.assertEqual(vm.v.get('126',0),0)
    def test_leave_preserves_progress_and_position(self):
        vm=BattleVM([4]);vm.v.update({'90':35,'14':1});self.play(vm)
        self.assertEqual(vm.v['90'],35);self.assertEqual(vm.v['14'],1);self.assertEqual(vm.v['130'],14);self.assertEqual(vm.v['131'],7)
    def test_b_button_is_safe_retreat(self):
        vm=BattleVM([0]);self.play(vm);self.assertEqual(vm.v.get('90',0),0)
    def test_pose_blocks_the_announced_spin(self):
        vm=BattleVM([1,3,4]);self.play(vm)
        self.assertEqual(vm.v['120'],22);self.assertEqual(vm.v['122'],3)
    def test_stats_avoid_dialogue_font_cache_and_own_their_tiles(self):
        from dance_battle import stats
        es=stats();self.assertTrue(all(e['command']=='EVENT_REPLACE_TILE_XY' for e in es))
        points=[(e['args']['x']['value'],e['args']['y']['value']) for e in es]
        self.assertEqual(len(points),len(set(points)))
        with Image.open(ROOT/'assets/backgrounds/despacio_dance_battle_v2.png') as im:
            patterns=[]
            for x,y in points:
                tile=im.crop((x*8,y*8,x*8+8,y*8+8))
                variants=[tile,tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT),tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM),tile.transpose(Image.Transpose.ROTATE_180)]
                patterns.append(min(t.tobytes() for t in variants))
            self.assertEqual(len(patterns),len(set(patterns)))
    def trigger(self):
        for p in (ROOT/'project/scenes/portola_despacio_interior/triggers').glob('*.gbsres'):
            t=json.loads(p.read_text())
            if t['id']==ENCOUNTER:return t['script']
        self.fail('Missing native walk-in trigger')
    def test_walk_in_latches_before_transition_and_does_not_retrigger(self):
        vm=BattleVM([])
        with self.assertRaises(SceneChange) as c:vm.run(self.trigger())
        self.assertEqual(c.exception.destination['sceneId'],SCENE)
        self.assertEqual(vm.v['127'],1);self.assertEqual(vm.v['128'],1)
        vm.run(self.trigger()) # returning at the same tile is safe
    def test_champions_are_not_forced_into_rematches(self):
        vm=BattleVM([]);vm.v['126']=1;vm.run(self.trigger())
        self.assertEqual(vm.v.get('127',0),0)
    def test_grounds_portal_rearms_an_unfinished_visit(self):
        vm=BattleVM([]);vm.v['127']=1
        scripts=[json.loads(p.read_text())['script'] for p in (ROOT/'project/scenes/portola_festival_grounds/triggers').glob('*.gbsres')]
        reset=next(es for es in scripts if es and es[0].get('args',{}).get('__portolaEncounterReset'))
        with self.assertRaises(SceneChange):vm.run(reset)
        self.assertEqual(vm.v['127'],0)
        with self.assertRaises(SceneChange):vm.run(self.trigger())
    def test_automatic_encounter_counts_as_meeting_orbit_once(self):
        vm=BattleVM([4]);vm.v.pop('74');vm.v.pop('110');vm.v['128']=1;self.play(vm)
        self.assertEqual(vm.v['74'],1);self.assertEqual(vm.v['90'],5)
        vm.moves=iter([4]);self.play(vm);self.assertEqual(vm.v['90'],5)
    def test_automatic_meeting_reconciles_the_five_djs_badge(self):
        vm=BattleVM([4]);vm.v.pop('74');vm.v.pop('110')
        vm.v.update({str(v):1 for v in range(70,74)});self.play(vm)
        self.assertEqual(vm.v['75'],1);self.assertEqual(vm.v['90'],30)
    def test_intro_really_slides_from_offscreen_and_lands_at_home(self):
        vm=BattleVM([]);vm.run(intro_slide())
        xs=[p[0] for actor,p in vm.position_history if actor==OPPONENT]
        self.assertGreater(xs[0],159);self.assertEqual(xs[-1],112)
        self.assertTrue(all(a>=b for a,b in zip(xs,xs[1:])))
        self.assertEqual(vm.positions['player'],(32,80));self.assertGreaterEqual(vm.frames,30)
    def test_every_move_restores_actor_positions(self):
        for actor,target in [('player',OPPONENT),(OPPONENT,'player')]:
            for kind in ['groove','spin','pose']:
                vm=BattleVM([]);vm.run(action(actor,kind,target))
                self.assertEqual(vm.positions['player'],(32,80));self.assertEqual(vm.positions[OPPONENT],(112,48))
    def test_music_changes_in_battle_and_returns_on_floor_with_mute_respected(self):
        import build_milestone as m
        vm=BattleVM([4]);self.play(vm);self.assertIn(BATTLE_MUSIC,vm.music)
        floor=json.loads((ROOT/'project/scenes/portola_despacio_interior/scene.gbsres').read_text())['script']
        vm.run(floor);self.assertEqual(vm.music[-1],m.MUSIC)
        muted=BattleVM([4]);muted.v['54']=1;self.play(muted);muted.run(floor)
        self.assertNotIn(BATTLE_MUSIC,muted.music);self.assertNotIn(m.MUSIC,muted.music);self.assertIn('stop',muted.music)
    def test_battle_song_is_distinct_and_keeps_a_sparse_native_arrangement(self):
        b=(ROOT/'assets/music/despacio_duel.uge').read_bytes()
        self.assertNotEqual(b,(ROOT/'assets/music/harbor_beat.uge').read_bytes())
        self.assertEqual(struct.unpack_from('<I',b)[0],5)
        offset=4+3*256+45*310+16*32
        self.assertEqual(struct.unpack_from('<II',b,offset),(6,4));offset+=8
        counts=[]
        for channel in range(4):
            self.assertEqual(struct.unpack_from('<I',b,offset)[0],channel);offset+=4;notes=0
            for row in range(64):
                note,ins,fx,param=struct.unpack_from('<iiiB',b,offset);offset+=13
                if note!=90:notes+=1
            counts.append(notes)
        self.assertEqual(counts,[16,8,16,16])
if __name__=='__main__':unittest.main()
