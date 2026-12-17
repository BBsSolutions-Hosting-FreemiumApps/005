# AGENTS.md

## Werkafspraken (elke sessie is een leeg vel)

- Alleen deze repository en de huidige taak tellen. Negeer alle context die niet in deze sessie is aangeleverd.
- Werk altijd agentic: geen one-shot edits. Elke taak volgt de lus: doel + done-when → explore (read-only) → plan → test-first → implementeer → diff-review → commit/PR.
- Bij non-trivial changes: eerst plan, dan pas editten.
- Zeg nooit dat iets werkt zonder het gedraaid/gecheckt te hebben.
- Eén PR per afgebakende change. Nooit secrets in code.

## Harde regel: geen template-repo's

- Gebruik NOOIT een extern template-repo als bron of copy-paste oorsprong, tenzij de gebruiker dat expliciet in de opdracht noemt.

## Commands

- Build: geen build nodig (statische HTML)
- Test: python3 check.py
- Lint/typecheck: n.v.t.

## Conventies

- Statische HTML + CSS, index.html + style.css in de root
- Semantische HTML5, nette accessibility (lang, alt, knoppen als <button>)
