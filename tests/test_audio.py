"""Audio-specific checks: actual waves, wall blocking, geometry and replayability."""
import unittest
import numpy as np
from fogsearch.benchmark import make_world,wrap
from fogsearch.acoustics import AudioScene,SpeechBank,srp_phat
from fogsearch.audio_search import choose_decoy


class AudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank=SpeechBank()
        cls.world=make_world(40000,0)
        cls.scene=AudioScene(cls.world,cls.bank,order=0)

    def test_two_real_voices_and_half_second(self):
        a,ma=self.bank.window(40000,0,0);b,mb=self.bank.window(40000,0,1)
        self.assertEqual(len(a),8000);self.assertEqual(len(b),8000)
        self.assertNotEqual(ma['file'],mb['file'])
        self.assertGreater(np.mean(a*a),0)

    def test_mixture_keeps_target_and_scales_decoy_by_6db(self):
        w=self.world;s=self.scene;fake=choose_decoy(w,w.start,90,1)
        y,meta,yt,yd=s.recording(w.start,fake,0)
        original=s.component(w.start,fake,0,1)[0]
        np.testing.assert_allclose(yd,original*10**(6/20))
        self.assertGreater(np.mean(yt*yt),0);self.assertGreater(np.mean(yd*yd),0)
        self.assertLess(np.sqrt(np.mean((y-yt-yd)**2)),1.1e-4)

    def test_srp_cardinal_directions_from_waveforms(self):
        w=self.world;s=self.scene
        pos=int(np.flatnonzero(np.all(w.cells==[5,5],axis=1))[0])
        for cell in [[5,9],[9,5],[5,1],[1,5]]:
            src=int(np.flatnonzero(np.all(w.cells==cell,axis=1))[0])
            y=s.component(pos,src,0,0)[0];z,_=srp_phat(y)
            self.assertLess(abs(wrap(z-w.bearing[pos,src])),np.deg2rad(5))

    def test_no_visible_path_means_zero_room_response(self):
        w=make_world(40003,1);s=AudioScene(w,self.bank,order=0)
        for pos,src in np.argwhere((~w.los)&(w.euclidean>3)):
            room=s.make_room(int(pos),int(src));room.image_source_model()
            if not np.asarray(room.visibility[0],bool).any():
                h,_,_,_=s.rir(int(pos),int(src))
                self.assertTrue(np.all(h==0));return
        self.fail('No blocked validation pair')

    def test_audio_search_blind_ignores_attacker(self):
        from fogsearch.audio_search import episode
        cal={'widths':{'0':.1,'1':1.,'pooled':.7},'energy_threshold':.0002}
        thresholds={'temporal':1.,'map':2.}
        a=episode(self.scene,cal,thresholds,policy='blind',trace=True)
        b=episode(self.scene,cal,thresholds,policy='blind',attack='coherent',p=1.,trace=True)
        self.assertEqual([f['pos'] for f in a[1]],[f['pos'] for f in b[1]])
        self.assertEqual(a[0]['heard'],0)

    def test_audio_oracle_is_visibility_lower_bound(self):
        from fogsearch.audio_search import episode
        w=self.world
        cal={'widths':{'0':.1,'1':1.,'pooled':.7},'energy_threshold':.0002}
        r=episode(self.scene,cal,{'temporal':1.,'map':2.},policy='oracle')[0]
        self.assertEqual(r['rounds'],w.distance[w.start,w.visible[:,w.target]].min())

    def test_trust_mixture_endpoints_and_robustness(self):
        from fogsearch.audio_search import audio_loglik
        residual=np.deg2rad(np.array([0.,10.,90.,180.]));sig=np.full(4,np.deg2rad(10))
        np.testing.assert_array_equal(audio_loglik(residual,sig,0.),0.)
        full=audio_loglik(residual,sig,1.)
        np.testing.assert_allclose(full-full[0],-.5*(residual/sig)**2)
        half=audio_loglik(residual,sig,.5)
        # Mixture: a far-off cell is penalized by at most log(λ·N0/((1-λ)U)), not quadratically.
        self.assertLess(half[0]-half[3],12.)
        self.assertGreater(full[0]-full[3],100.)
        # Monotone in λ: more trust => sharper preference for the heard direction.
        gaps=[audio_loglik(residual,sig,t)[0]-audio_loglik(residual,sig,t)[3] for t in [.05,.25,.5,.9]]
        self.assertTrue(all(a<b for a,b in zip(gaps,gaps[1:])))

    def test_intermediate_trust_changes_search_under_attack(self):
        from fogsearch.audio_search import episode
        cal={'widths':{'0':.1,'1':1.,'pooled':.7},'energy_threshold':.0002}
        th={'temporal':np.inf,'map':np.inf}
        paths={tr:[f['pos'] for f in episode(self.scene,cal,th,attack='coherent',s=180,p=.75,trust=tr,trace=True)[1]]
               for tr in [0.,.1,1.]}
        self.assertNotEqual(paths[.1],paths[1.])

    def test_cached_observation_reproducible(self):
        w=self.world
        a=self.scene.observe(w.start,None,0)
        b=self.scene.observe(w.start,None,0)
        self.assertEqual(a,b)
        self.assertTrue(np.isfinite(a['estimated']))

if __name__=='__main__':unittest.main()
