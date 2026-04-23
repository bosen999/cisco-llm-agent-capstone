# Cisco LLM Agent Capstone

## Overview
This project explores how LLM agents can improve performance through evolving context at inference time, rather than through model fine-tuning.

## Current Focus (Week 1–2)
- Understand the project scope and research direction
- Review relevant literature on:
  - LLM agents
  - memory and context management
  - long-horizon task solving
- Explore the AppWorld benchmark

## Resources
- AppWorld: https://github.com/stonybrooknlp/appworld/

## Team
- Bosen Yang
- Ginger Zhou
- Zimo Jiang
- Yuwei Tang

# Mini ACE Baseline

This project is a small-scale baseline implementation inspired by the ACE (Agentic Context Engineering) framework.

## Current Goal
Build a minimal Generator–Reflector–Curator pipeline that:
- runs tasks
- stores trajectories
- reflects on outcomes
- updates a structured playbook

## Structure
- `data/`: task subset
- `playbook/`: structured context memory
- `src/`: pipeline scripts
- `logs/`: generated trajectories and reflections
- `results/`: summary outputs

## Current Status
Initial pipeline setup completed and running locally.

## Notes
This repository is in the early research phase and will be updated as the project progresses.
