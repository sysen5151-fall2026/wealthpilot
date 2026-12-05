# F.6 requirements and allocation evidence

The [Chapter 13 implementation matrix](integration-traceability.md) contains the canonical functional and component requirement-to-test mapping. This page records the allocation rationale and which claims still need model or user evidence.

## Proposed system-wide allocation for the video

Use the educational-simulation safety obligation, previously recorded as NFR-04, only after confirming its current name and wording in Innoslate. Its intended condition is zero real transactions or modifications to actual brokerage accounts. The code records CS6.2.4 as the C.6 simulation-only interface obligation.

**Method: equivalence for the applicable simulation-only constraint.** C.6 inherits the prohibition unchanged: plan delivery may explain, present and save an educational plan, but may not turn that process into real trading. This is a categorical boundary condition with no numeric budget to divide, so apportionment does not apply to this example. No combination of relaxed component conditions is proposed, so synthesis is not the intended argument. Equivalence concerns the inherited prohibition within C.6's scope, not every aspect of system safety.

Evidence includes `test_CS6_2_4_only_simulation_controls_are_offered`, `test_SR_14_learner_interface_offers_no_brokerage_controls`, and the unchanged-portfolio test. These checks cover the stated UI and save paths; they are not a complete security audit.

In Innoslate, show the system-wide requirement, the component requirement under C.6, and the relationship recording the allocation. Record the method and rationale in the model's supported attribute or description. Do not claim this cloud link was added by the repository update.

## Outstanding evidence

- CS6.2.1 specifies a 2 s condition over 100 runs. The [Chapter 13 30-run HTTP benchmark](../evidence/ch13-real-model-benchmark.json) supplies comparative integration data. Full 100-run component qualification has not been completed.
- CS6.2.2 empirical novice comprehension is not established by scripted AI-role answers.
- N-01–N-08 coursework checks execute under the adapted AI-role method in SPEC.md. N-05 runs 30 seeded contract cases. Original human-study targets remain reference obligations.
- Obtain a GitHub Actions run after committing the update. Local pytest output is not hosted CI evidence.
