import unittest
import ast
from pathlib import Path

import dexjoco
from tasks import TASKS

import numpy as np

from control import Session, DEMO


class RegistryTest(unittest.TestCase):
    def test_all_official_tasks(self):
        # Read only the registry literal, without importing the training framework.
        path = Path(dexjoco.__file__).parent / "env_factory.py"
        registry = next(node for node in ast.parse(path.read_text()).body
                        if isinstance(node, ast.Assign) and node.targets[0].id == "TASK_IDS")
        self.assertEqual(ast.literal_eval(registry.value),
                         {name: i for i, name in enumerate(TASKS)})


class UnlimitedSessionTest(unittest.TestCase):
    def test_deadline_does_not_end_any_task(self):
        for task in TASKS:
            with self.subTest(task=task):
                s = Session(0, task)
                try:
                    limit = s.env._max_episode_steps
                    s.ticks = 3 * limit - 1
                    machine = s.env.state_machine
                    machine.step_count = limit - 1
                    s.tick()
                    s.tick()
                    self.assertIsNone(s.outcome)
                    self.assertEqual(s.ticks, 3 * limit + 1)
                    self.assertLess(machine.step_count, limit)
                    if task == 'bimanual_unlock_ipad':
                        machine.update([1])
                        machine.step_count = limit - 1
                        s.tick()
                        machine.update([2])
                        machine.update([3])
                        for _ in range(50):
                            s.tick()
                        self.assertTrue(s.success)
                        s.reset()
                        machine = s.env.state_machine
                        machine.update([9])
                        s.tick()
                        self.assertEqual(s.outcome, 'failed')
                finally:
                    s.env.close()


class ControlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Session(0)

    @classmethod
    def tearDownClass(cls):
        cls.s.env.close()

    def setUp(self):
        self.s.reset()

    def test_mirror_and_undo(self):
        s = self.s
        for key in '37':
            s.press(key)
        for _ in range(12):
            s.tick()
        left, right = [hand.action() for hand in s.hands.values()]
        self.assertAlmostEqual(left[15], -right[7])
        np.testing.assert_allclose(left[16:19], right[8:11])
        qpos = s.env.data.qpos.copy()
        for key in '1ngp':
            s.press(key)
        np.testing.assert_array_equal(qpos, s.env.data.qpos)
        self.assertEqual(s.keys, '371n')
        self.assertEqual(s.ticks, 12)

    def test_step_sizes(self):
        for key, mm, deg, curl, trim in [('4', 10, 5, .05, .1), ('5', 30, 15, .2, .3), ('6', 100, 30, .5, .5)]:
            with self.subTest(key=key):
                self.s.reset()
                hand = self.s.hands['right']
                start = hand.pos.copy()
                rot = hand.rot
                for command in key + 'wox':
                    self.s.press(command)
                np.testing.assert_allclose(hand.pos - start, [mm/1000, 0, 0])
                self.assertAlmostEqual(np.rad2deg((hand.rot * rot.inv()).magnitude()), deg)
                self.assertAlmostEqual(hand.amount, curl)
                self.s.press('y')
                self.s.press('g')
                self.assertAlmostEqual(hand.q[0, 1], trim)

    def test_wrist_frame(self):
        s = self.s
        hand = s.hands['right']
        initial = hand.pos.copy()
        for key in 'me':
            s.press(key)
        self.assertLess(hand.pos[2] - initial[2], -.014)
        self.assertEqual(s.ticks, 0)

    def test_demo_lifts_peg(self):
        peg = self.s.env.data.body('industreal_round_peg_8mm')
        start = peg.xpos[2]
        self.s.demo_until = 0
        for _ in range(1000):
            self.s.tick()
            if self.s.demo_until is None:
                break
        self.assertIsNone(self.s.demo_until)
        self.assertEqual(self.s.keys, DEMO)
        self.assertGreater(peg.xpos[2] - start, .14)
        self.assertGreaterEqual(sum(self.s.status()['hands']['right']['touch']), 2)


if __name__ == '__main__':
    unittest.main()
