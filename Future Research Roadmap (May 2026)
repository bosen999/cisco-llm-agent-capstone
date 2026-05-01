## Future Roadmap: May 2026
The following objectives outline our development plan for the next two weeks, focusing on scaling the framework and increasing agent reasoning capabilities.

### Phase 1: Scalability & Intelligent Reflection (Week 1)
* **Full-Scale Dataset Validation:**
    * Transition from the 100-sample subset to the **complete FiNER training/validation/test split**.
    * Analyze the stability of the evolving playbook across large-scale datasets to ensure consistent performance gains.
* **Reflector Upgrade:**
    * Replace the current rule-based Reflector with an **LLM-based Reflector (GPT-4o-mini)**.
    * Shift from simple log extraction to synthesizing higher-order semantic lessons and complex heuristics from agent trajectories.

### Phase 2: AppWorld Depth & Complex Task Solving (Week 2)
* **Long-Horizon Task Expansion:**
    * Extend trajectory logging and playbook adaptation to a broader range of **AppWorld task categories**.
    * Evaluate the agent's ability to handle multi-step tool use and intricate API dependencies.
* **Generator Optimization:**
    * Implement an **LLM-based Generator/Agent** within the AppWorld environment to replace initial rule-based scripts.
    * Benchmark the agent’s zero-shot success rate when guided by the evolved, structured playbook.
* **Refinement of Playbook Schema:**
    * Analyze `curator_operations_diff.jsonl` to optimize the structure of "common mistakes" and "context clues".
    * Ensure the playbook remains efficient by minimizing token overhead while maximizing instructional value.

---

## Repository Structure
* `src/`: Core pipeline scripts for the Generator, Reflector, and Curator.
* `playbook/`: Structured context memory updated dynamically by the agent.
* `data/`: Task subsets for FiNER and AppWorld benchmarks.
* `logs/`: Detailed trajectory artifacts and reflection logs.
* `results/`: Summarized performance metrics and evaluation reports.

## 👥 Team
* Bosen Yang, Ginger Zhou, Zimo Jiang, Yuwei Tang.
