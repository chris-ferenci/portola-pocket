"""Guard the startup friction and sparse soundtrack requested in playtesting."""
import json,struct,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class QuickStartTests(unittest.TestCase):
    def test_launch_and_carousel_have_no_dialogue_or_confirmation_menu(self):
        for folder in ['portola_welcome_and_avatar_selection','portola_avatar_cap','portola_avatar_crop','portola_avatar_bob']:
            scene=json.loads((ROOT/'project/scenes'/folder/'scene.gbsres').read_text())
            def walk(events):
                for e in events:
                    self.assertNotIn(e['command'],['EVENT_TEXT','EVENT_MENU'])
                    for branch in e.get('children',{}).values():walk(branch)
            walk(scene['script'])
    def test_map_arrival_has_no_first_visit_dialogue(self):
        scene=json.loads((ROOT/'project/scenes/portola_festival_grounds/scene.gbsres').read_text())
        for e in scene['script']:
            self.assertNotEqual(e['command'],'EVENT_TEXT')
            condition=e.get('args',{}).get('condition',{})
            self.assertNotEqual(condition.get('valueA'),{'type':'variable','value':'57'})
    def test_actual_song_keeps_drums_and_adds_one_soft_bass_channel(self):
        data=(ROOT/'assets/music/harbor_beat.uge').read_bytes()
        self.assertEqual(struct.unpack_from('<I',data)[0],5)
        start=4+3*256
        for i in [0,30]:self.assertEqual(struct.unpack_from('<I',data,start+i*310+266)[0],1)
        offset=start+45*310+16*32
        ticks,count=struct.unpack_from('<II',data,offset);self.assertEqual(ticks,7);self.assertEqual(count,4);offset+=8
        for channel in range(4):
            self.assertEqual(struct.unpack_from('<I',data,offset)[0],channel);offset+=4
            notes=[]
            for row in range(64):
                note,instrument,fx,param=struct.unpack_from('<iiiB',data,offset);offset+=13
                if note!=90:notes.append((row,note,instrument))
            if channel==0:self.assertEqual(notes,[(r,18,1) for r in range(0,64,4)])
            elif channel==3:self.assertEqual(notes,[(r,48,1) for r in range(2,64,4)])
            elif channel==2:
                self.assertEqual(len(notes),16)
                self.assertTrue(all(17<=note<=31 and instrument==1 for _,note,instrument in notes))
                self.assertEqual([row%16 for row,_,_ in notes],[0,6,8,14]*4)
            else:self.assertEqual(notes,[])
if __name__=='__main__':unittest.main()
