"""DexJoCo 1 Gym environments without the optional LeRobot training stack."""
from dexjoco.envs.bimanual_assembly import BimanualAssemblyEnv
from dexjoco.envs.bimanual_hanoi import BimanualHanoiEnv
from dexjoco.envs.bimanual_microwave_cook import BimanualMicrowaveCookEnv
from dexjoco.envs.bimanual_photograph import BimanualPhotographEnv
from dexjoco.envs.bimanual_unlock_ipad import BimanualUnlockIpadEnv
from dexjoco.envs.click_mouse import ClickMouseEnv
from dexjoco.envs.fold_glasses import FoldGlassesEnv
from dexjoco.envs.hammer_nail import HammerNailEnv
from dexjoco.envs.pick_bucket import PickBucketEnv
from dexjoco.envs.pinch_tongs import PinchTongsEnv
from dexjoco.envs.water_plant import WaterPlantEnv

# Order matches dexjoco.env_factory.TASK_IDS. See test_control.py.
ENVIRONMENTS = {cls.task: cls for cls in (
    WaterPlantEnv, FoldGlassesEnv, ClickMouseEnv, PinchTongsEnv, PickBucketEnv,
    HammerNailEnv, BimanualMicrowaveCookEnv, BimanualUnlockIpadEnv,
    BimanualHanoiEnv, BimanualAssemblyEnv, BimanualPhotographEnv,
)}
TASKS = {name: cls.task_description for name, cls in ENVIRONMENTS.items()}
DEFAULT = "bimanual_assembly"


def make_env(task, seed):
    return ENVIRONMENTS[task](seed=seed, render_mode="none", action_format="quaternion")
