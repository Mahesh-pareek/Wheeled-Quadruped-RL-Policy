# final_trot_gallop_v1_lazy

The same policy as `final_trot_gallop_v1` (same nets, settings and `variant.json`), only faster per step. Built with the tree's `build.py`, with two additions to `blocks.py`:

- **Lazy tick for the trot and gallop nets** (Stride-format wrappers). When a slot's output is unused this step, the net updates its own state, using the 6 small classifiers, plus each expert's heading filter, and skips the big matrix multiplies. Before this, all 4 trot copies and the gallop ran in full every step.
- **Zero-weight skip** inside a net that is in use. An expert whose blend weight is exactly 0 this step only updates its filter:
  - the pose expert, without a pose command;
  - robust and sprint, below 7 m/s;
  - recovery, unless it is selected.

Our check, trot and gallop nets each: a lazy copy against a full copy over 1,800 steps, ticks on 60 % of steps, commands 0–9, pose commands, gyro / tilt spikes. **Max action difference 0.**
Per call on a laptop core: full forward 1.55 ms → 1.09 ms; unused-slot tick 0.65 ms.
The whole-tree check against `final_trot_gallop_v1` was still running when this was sent; the result will follow.

**Known issue for both versions:** on the organisers' flat floor (`scene_flat.xml`, almost no rolling resistance), our 12 standstill starts give 1 lock and 3 falls. The shipped final.pt gives 0 / 0 there, and the trot net on its own gives 2 / 2. The falls are sudden starts with 6–12 kg. On the realistic floor it is 0 / 0.
