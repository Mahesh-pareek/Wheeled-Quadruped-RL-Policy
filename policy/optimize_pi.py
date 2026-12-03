"""Optimize an unfrozen DHAV-1W TorchScript policy for the Pi 4B CPU.

Usage: python optimize_pi.py INPUT.pt OUTPUT.pt
Only run this on trusted policies. The supported inference contract is
float32 CPU observations, forward(obs) and reset(). Use the supplied eqcheck
on the target CPU for each new policy and torch version.
"""
import argparse
import collections
import hashlib
import os
from pathlib import Path
import tempfile
from zipfile import ZipFile

import torch


def pad_dense_weights(model):
    # The old pointers must be captured before the first shared parameter changes.
    entries = []
    for module in model.modules():
        if module.original_name == "Linear":
            weight = module.weight
            if weight.dtype != torch.float32:
                raise ValueError("expected float32 linear weights")
            if weight.ndim == 2 and weight.shape[1] >= 128:
                key = (weight.data_ptr(), tuple(weight.shape), tuple(weight.stride()))
                entries.append((key, weight))
    if not entries:
        raise ValueError("expected unfrozen scripted Linear modules with at least 128 inputs")

    padded = {}
    with torch.no_grad():
        for key, weight in entries:
            if key not in padded:
                cols = weight.shape[1]
                padded[key] = torch.nn.functional.pad(weight, (0, 8))[:, :cols]
            weight.set_(padded[key])
    return len(padded)


def strip_views_and_finite_mask(graph):
    counts = collections.Counter()

    def visit(block):
        for node in list(block.nodes()):
            for child in node.blocks():
                visit(child)
            inputs = list(node.inputs())
            # The JIT can choose either operand order for scalar integer +.
            # Give index arithmetic a stable representation across processes.
            if node.kind() == 'aten::add' and len(inputs) == 2:
                left, right = inputs
                if (left.type().kind() == right.type().kind() == 'IntType'
                        and left.node().kind() == 'prim::Constant'
                        and right.node().kind() != 'prim::Constant'):
                    node.replaceInput(0, right)
                    node.replaceInput(1, left)
            if node.kind() == 'aten::slice' and len(inputs) == 5:
                dim, start, end, step = inputs[1:]
                if all(v.node().kind() == 'prim::Constant' for v in (dim, start, end, step)):
                    if (dim.toIValue() == 0 and start.toIValue() in (0, None)
                            and end.toIValue() in (2**63 - 1, None) and step.toIValue() == 1):
                        node.output().replaceAllUsesWith(inputs[0])
                        counts['full slices removed'] += 1
            if node.kind() == 'aten::where' and len(inputs) == 3:
                condition, value, other = inputs
                finite, zeros = condition.node(), other.node()
                if (finite.kind() == 'aten::isfinite' and zeros.kind() == 'aten::zeros_like'
                        and finite.inputsAt(0) == value and zeros.inputsAt(0) == value
                        and all(arg.node().kind() == 'prim::Constant' and arg.toIValue() is None
                                for arg in list(zeros.inputs())[1:])):
                    with graph.insert_point_guard(node):
                        zero = graph.insertConstant(0.0)
                        clean = graph.create('aten::nan_to_num', [value, zero, zero, zero], 1)
                        graph.insertNode(clean)
                        clean.output().setType(node.output().type())
                    node.output().replaceAllUsesWith(clean.output())
                    counts['finite masks simplified'] += 1
    visit(graph)
    torch._C._jit_pass_dce(graph)
    graph.lint()
    return counts


def optimize(source, destination):
    torch.set_num_threads(1)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        work = Path(directory)
        model = torch.jit.load(str(source), map_location="cpu").eval()
        if "reset" not in model._c._method_names():
            raise ValueError("policy must export reset()")
        count = pad_dense_weights(model)
        # Use fixed internal archive names for every output path.
        model.save(str(work / "padded.pt"))
        model = torch.jit.load(str(work / "padded.pt"), map_location="cpu").eval()
        model = torch.jit.freeze(model, preserved_attrs=["reset"], optimize_numerics=False)
        for method in ("forward", "reset"):
            stats = strip_views_and_finite_mask(model._c._get_method(method).graph)
            print(method, dict(stats))
        raw = work / "compiled.pt"
        model.save(str(raw))
        temporary = work / "final.pt"
        # Source maps refer to build-time paths and do not participate in inference.
        # Use the Torch archive writer so tensor records retain their usual alignment.
        with ZipFile(raw) as archive:
            writer = torch._C.PyTorchFileWriter(str(temporary))
            for record in sorted(archive.namelist()):
                name = record.split("/", 1)[1]
                if name.endswith(".debug_pkl") or name == ".data/serialization_id":
                    continue
                payload = archive.read(record)
                writer.write_record(name, payload, len(payload))
            writer.write_end_of_file()
        digest = hashlib.sha256(temporary.read_bytes()).hexdigest()
        os.replace(temporary, destination)
    print(f"{count} distinct dense weights padded; SHA-256 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    optimize(args.input, args.output)
