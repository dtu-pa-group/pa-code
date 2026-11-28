"""Conservative termination check for the supported JPAMB bytecode model."""

import jvm


def nontermination_prediction(bytecode, method_id, *, incomplete):
    """Exclude nontermination only after complete, call-free, acyclic analysis.

    Jump targets are instruction indices (not JVM byte offsets). Any backward
    or self jump is conservatively a possible loop, even if it has an exit.
    Calls include library calls and constructors; no callee summaries are used.
    Finishing abstract interpretation alone does not prove a loop terminates.
    """
    if incomplete:
        return "maybe"
    try:
        opcodes = bytecode.getmethod(method_id).opcodes
        for index, opcode in enumerate(opcodes):
            if isinstance(opcode, (jvm.InvokeStatic, jvm.InvokeVirtual,
                                   jvm.InvokeInterface, jvm.InvokeSpecial)):
                return "maybe"
            if isinstance(opcode, (jvm.Goto, jvm.If, jvm.Ifz)):
                if not index < opcode.target < len(opcodes):
                    return "maybe"
    except NotImplementedError:
        return "maybe"
    return "no" if opcodes else "maybe"
