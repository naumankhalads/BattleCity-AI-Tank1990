# BattleCity-AI-Tank1990

AI-powered recreation of the classic **Battle City (Tank 1990)** game built with **Python** and **Pygame**, featuring advanced Artificial Intelligence concepts including **CSP-based procedural map generation**, **BFS/Greedy/A*** pathfinding, and **Minimax with Alpha-Beta Pruning** for Boss AI behavior.

---

## Features

* 🎮 Classic top-down Battle City gameplay
* 🧠 AI-powered enemy tank behaviors
* 🗺️ Procedural map generation using CSP & Backtracking
* 🔍 BFS, Greedy Best-First, and A* pathfinding algorithms
* ♟️ Boss Tank with Minimax + Alpha-Beta Pruning
* 💥 Dynamic bullet physics and destructible environments
* 🌲 Multiple terrain types (Brick, Steel, Water, Forest)
* ⚡ Real-time enemy spawning and adaptive gameplay
* 🏆 Multi-level progression with increasing difficulty

---

## AI Concepts Implemented

### Module A — Constraint Satisfaction Problem (CSP)

* Procedural map generation
* Backtracking with forward checking
* Reachability and fairness constraints

### Module B — Search Algorithms

* **BFS** → Basic Tank
* **Greedy Best-First Search** → Fast Tank
* **A*** → Armor Tank

### Module C — Adversarial Search

* Minimax Algorithm
* Alpha-Beta Pruning
* Multi-phase Boss AI

---

## Technologies Used

* Python
* Pygame
* Object-Oriented Programming (OOP)
* Artificial Intelligence Algorithms

---

## Project Structure

```bash
BattleCity-AI-Tank1990/
│── main.py
│── game.py
│── tanks.py
│── bullet.py
│── pathfinding.py
│── minimax.py
│── map_generator.py
│── renderer.py
│── constants.py
```

---

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/BattleCity-AI-Tank1990.git
cd BattleCity-AI-Tank1990
```

Install dependencies:

```bash
pip install pygame
```

Run the game:

```bash
python main.py
```

---

## Gameplay Levels

| Level      | AI Focus                     |
| ---------- | ---------------------------- |
| Level 1    | BFS & Dynamic Re-planning    |
| Level 2    | A* Cost-aware Pathfinding    |
| Boss Level | Minimax + Alpha-Beta Pruning |

---

## License

This project is developed for educational purposes as part of the **Artificial Intelligence Lab (AL2002)** course.
