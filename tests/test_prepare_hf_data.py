from pathlib import Path
import importlib.util

def test_prepare_script_exists():
    path = Path(__file__).resolve().parents[1] / 'scripts' / 'prepare_hf_data.py'
    assert path.is_file()
    spec = importlib.util.spec_from_file_location('prepare_hf_data', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert len(module.EXPECTED) == 2
    assert all(len(v) == 64 for v in module.EXPECTED.values())
