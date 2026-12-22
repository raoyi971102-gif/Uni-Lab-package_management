"""Offline regression tests for generated and checked-in packages."""

import ast
import csv
import io
import keyword
import runpy
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

import pytest

import generate_plc_drivers as plc
from unilab_package_builder import (
    ConfigError,
    ModuleCatalog,
    ProjectConfig,
    ScaffoldError,
    generate_project,
)
from unilab_package_builder.acceptance import generate_acceptance_bundle
from unilab_package_builder.scaffold import _render_protocol_csv, _split_trigger_node

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ProjectConfig("demo-devices", "demo_devices", ("refrigerator",), driver_mode="opcua")


@pytest.fixture
def project_dir():
    with TemporaryDirectory() as directory:
        yield Path(directory)


@pytest.fixture(scope="module")
def catalog():
    return ModuleCatalog(ROOT)


def test_no_python_keywords_in_package_names():
    for word in keyword.kwlist:
        with pytest.raises(ConfigError, match="package_name"):
            replace(CONFIG, package_name=word).validate()
    replace(CONFIG, package_name="class_devices").validate()


def test_point_table_is_lossless(catalog):
    assert len(catalog.modules) == 139
    for module in catalog.modules:
        rows = list(csv.DictReader(io.StringIO(_render_protocol_csv(module))))
        names = [r["name"] for r in rows]
        assert len(names) == len(set(names)), module.device_id
        assert len(rows) == len(module.properties) + sum(
            1 if a.parameter_spec else 2 for a in module.actions
        )
        assert len({a.name for a in (*module.actions, *module.properties)}) == (
            len(module.actions) + len(module.properties)
        )
        for prop in module.properties:
            row = next(r for r in rows if r["source_name"] == prop.name)
            assert (row["name"], row["data_type"]) == (prop.opcua_node, prop.parameter_spec)


def test_reject_unresolved_collisions(catalog):
    module = catalog.get("pouch_cell_assembly_station")
    status, running = module.properties[:2]
    assert (status.parameter_spec, running.parameter_spec) == ("str", "bool")
    for kind in ("str", "bool"):
        duplicate = replace(running, opcua_node=status.opcua_node, parameter_spec=kind)
        with pytest.raises(ScaffoldError, match="重复"):
            _render_protocol_csv(replace(module, properties=(status, duplicate)))


def test_slash_inside_browse_names(catalog):
    module = catalog.get("high_low_temp_metal_bath")
    rows = list(csv.DictReader(io.StringIO(_render_protocol_csv(module))))
    for name, verb in (("start_heat_cool", "启动"), ("stop_heat_cool", "停止")):
        assert [r["name"] for r in rows if r["source_name"] == name] == [
            f"加热/制冷{verb}触发", f"加热/制冷{verb}完成"
        ]
    assert _split_trigger_node("A_Trigger/A_Complete", "") == ("A_Trigger", "A_Complete")
    with pytest.raises(ScaffoldError):
        _split_trigger_node("A / B / C", "")


def test_generator_reproducible_and_matches_templates():
    rows = plc.load_rows()
    plc.prepare_rows(rows)
    assert rows == plc.load_rows()
    paths = plc.load_category_paths()
    devices = plc.group_by_device(rows, paths)

    def public_methods(source):
        tree = ast.parse(source)
        return {
            n.name: ast.unparse(n.args)
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
        }

    for name in paths:
        package = ROOT / "packages" / name / name
        driver = (package / f"{name}_plc.py").read_text(encoding="utf-8")
        assert plc.render_file(name, devices[name]) == driver, name
        assert "display_name=" in driver
        assert public_methods(driver) == public_methods((package / f"{name}.py").read_bytes())
        assert not any(isinstance(n, ast.ImportFrom) for n in ast.parse(
            (package / "__init__.py").read_bytes()
        ).body)


@pytest.mark.parametrize("mode", ["template", "opcua"])
def test_export_all_modules(project_dir, catalog, mode):
    config = replace(CONFIG, modules=tuple(m.device_id for m in catalog.modules), driver_mode=mode)
    files = generate_project(config, catalog, project_dir)
    for path in files:
        if path.suffix == ".py":
            compile(path.read_bytes(), str(path), "exec")
            if path.parent.name == "devices" and path.name != "__init__.py":
                source = path.read_text(encoding="utf-8")
                assert "display_name=" in source and "displayname=" not in source
            if path.name == "__init__.py":
                assert not any(isinstance(n, ast.ImportFrom) for n in ast.parse(path.read_bytes()).body)


@pytest.fixture
def drivers(project_dir, catalog):
    generate_project(CONFIG, catalog, project_dir)
    package = project_dir / CONFIG.package_name

    def decorator(**kwargs):
        return lambda target: target

    def device(*, id, category, description, display_name):
        # Match the keyword accepted by the minimum supported UniLab OS release.
        return lambda target: target

    stubs = {
        "unilabos.registry.decorators": SimpleNamespace(
            action=decorator, device=device, topic_config=decorator
        ),
        "unilabos.device_comms.universal_driver": SimpleNamespace(UniversalDriver=object),
        "unilabos.utils.log": SimpleNamespace(logger=Mock()),
        "opcua": SimpleNamespace(Client=Mock()),
        "base_opcua_client": SimpleNamespace(OpcUaClientWithSubscription=object),
    }
    with patch.dict(sys.modules, stubs):
        runtime = runpy.run_path(str(package / "opcua.py"))["OpcUaDeviceClient"]
        sys.modules["demo_devices.opcua"] = SimpleNamespace(OpcUaDeviceClient=runtime)
        exported = runpy.run_path(str(package / "devices/refrigerator.py"))["Refrigerator"]
        legacy = ROOT / "packages/refrigerator/refrigerator/refrigerator_plc.py"
        checked_in = runpy.run_path(str(legacy))["RefrigeratorPLC"]
        yield exported, checked_in


def test_resolution_order_and_duplicate_rows(drivers, project_dir):
    exported, _ = drivers
    client = exported("opc.tcp://offline", auto_connect=False, node_id_map={"n": "map"},
                      node_id_prefix="prefix:")
    client.client.get_node.side_effect = lambda name: name
    assert client._resolve_node("n", "csv") == "csv"
    assert client._resolve_node("n", "") == "map"
    assert client._resolve_node("other", "") == "prefix:other"
    client.node_id_prefix = ""
    client._find_by_browse_name = Mock(return_value="browse")
    assert client._resolve_node("other", "") == "browse"
    table = project_dir / "duplicate.csv"
    table.write_text("name,node_type,data_type\n" + "n,VARIABLE,bool\n" * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="重复"):
        client._load_protocol(table)


@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("outcome", ["ok", "timeout", "read_error", "reset_timeout"])
def test_handshake_always_resets(drivers, legacy, outcome):
    device = Mock()
    driver = drivers[int(legacy)]
    trigger = "Run_Trigger" if legacy else "运行触发"
    wait_true = device._wait_until_true if legacy else device.wait_until_true
    wait_false = device._wait_until_false if legacy else device.wait_until_false
    wait_true.return_value = outcome != "timeout"
    wait_false.return_value = outcome != "reset_timeout"
    if outcome == "read_error":
        wait_true.side_effect = ConnectionError("offline")
    if outcome == "ok":
        assert driver.run(device)["success"]
    else:
        expected = ConnectionError if outcome == "read_error" else ValueError if legacy else TimeoutError
        with pytest.raises(expected):
            driver.run(device)
    assert device.set_node_value.call_args_list == [call(trigger, True), call(trigger, False)]
    assert wait_false.called == (outcome in ("ok", "reset_timeout"))


def test_failed_legacy_reset_is_not_success(drivers):
    device = Mock()
    device.set_node_value.side_effect = [True, False]
    with pytest.raises(ConnectionError, match="复位"):
        drivers[1].run(device)


def test_acceptance_cli(project_dir, catalog):
    generate_acceptance_bundle(CONFIG, catalog, project_dir)
    path = next(project_dir.glob("plc_acceptance/bundles/*/mappings/*.yaml"))

    def check(*args):
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-m", "plc_acceptance.cli", *args],
            cwd=project_dir, capture_output=True, encoding="utf-8", timeout=20,
        )

    assert check("validate").returncode == 1
    for content in ("", "{}", "[]", "[", "csv_path: '  '\nnamespace_uri: 42"):
        path.write_text(content, encoding="utf-8")
        result = check("validate")
        assert result.returncode == 1 and "BLOCKED" in result.stdout, result.stderr
    path.write_text("csv_path: test.csv\nnamespace_uri: urn:test\nnode_id_prefix: ns=2;s=Test",
                    encoding="utf-8")
    result = check("validate")
    assert result.returncode == 0 and "BLOCKED" not in result.stdout, result.stderr
    assert check("run").returncode == 1
    case = path.parents[1] / "tests/project/selection.yaml"
    case.write_text("node: ns=2;i=45", encoding="utf-8")
    assert check("validate").returncode == 1
