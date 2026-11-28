"""Termination predictions through real static domains and the engine."""

from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine
import jpamb
import jvm
import static
from termination import nontermination_prediction


@pytest.mark.parametrize("selection", [
    "sign", "interval", "string", "sign,interval", "sign,string",
    "interval,string", "sign,interval,string",
])
@pytest.mark.parametrize("method,expected", [
    ("Simple.doNothing:()V", "no"),
    ("Loops.forever:()V", "maybe"),
    ("Calls.callsAssertTrue:()V", "maybe"),
])
def test_standalone_static_domains(selection, method, expected, monkeypatch, capsys):
    monkeypatch.chdir(engine.ROOT)
    monkeypatch.setattr(sys, "argv", ["static-analysis", "--abstractions", selection,
                                     "jpamb.cases." + method])
    static.analyse()
    predictions = dict(line.split(";", 1) for line in capsys.readouterr().out.splitlines())
    assert predictions["*"] == expected


@pytest.mark.parametrize("name", ["static_sign", "static_int", "static_string"])
@pytest.mark.parametrize("method,expected", [
    ("Simple.doNothing:()V", "no"),
    ("Loops.forever:()V", "maybe"),
    ("Calls.callsAssertTrue:()V", "maybe"),
])
def test_engine_static_domains(name, method, expected):
    bc = jpamb.Bytecode(jpamb.Suite(engine.ROOT), jpamb.utils.Effect(None), {})
    assert engine.run([name], "jpamb.cases." + method, bytecode=bc)["*"] == expected


@pytest.mark.parametrize("opcode", [
    jvm.Goto(offset=80, target=0),
    jvm.If(offset=80, condition=jvm.CmpOpr.Eq, target=0),
    jvm.Ifz(offset=80, condition=jvm.CmpOpr.Eq, target=0),
])
def test_back_edges_remain_unknown_even_after_fixpoint(opcode):
    bc = SimpleNamespace(getmethod=lambda _: SimpleNamespace(opcodes=[opcode]))
    assert nontermination_prediction(bc, None, incomplete=False) == "maybe"


def test_forward_branch_uses_instruction_index_not_byte_offset():
    bc = SimpleNamespace(getmethod=lambda _: SimpleNamespace(opcodes=[
        jvm.Goto(offset=80, target=1), jvm.Return(offset=90, type=None),
    ]))
    assert nontermination_prediction(bc, None, incomplete=False) == "no"
    assert nontermination_prediction(bc, None, incomplete=True) == "maybe"


def test_engine_budget_exhaustion_remains_maybe(monkeypatch):
    ai = SimpleNamespace(worklist=[0], step=lambda: (0, set()))
    monkeypatch.setattr(static.AbstractInterpreter, "initial", lambda *args: ai)
    bc = jpamb.Bytecode(jpamb.Suite(engine.ROOT), jpamb.utils.Effect(None), {})
    assert engine.run(["static_sign"], "jpamb.cases.Simple.doNothing:()V", bytecode=bc)["*"] == "maybe"
