"""Interactive hash-algorithm selection for FolderHash CLI.

Presents a numbered menu built from the algorithm registry and parses the
user's choice. Selection supports a single index, multiple comma- or
space-separated indices, and a dedicated "Select All" entry. Invalid input
is rejected with a clear message and the prompt is repeated rather than
crashing.

The prompt/echo functions are injected so the logic is fully testable without
real stdin/stdout.
"""

from __future__ import annotations

from typing import Callable

from folderhash.algorithms import HashAlgorithm, HashRegistry

#: Function that returns a line of user input given a prompt.
InputFn = Callable[[str], str]
#: Function that displays a line to the user.
OutputFn = Callable[[str], None]


class AlgorithmSelector:
    """Drives the interactive algorithm-selection menu."""

    def __init__(
        self,
        registry: HashRegistry,
        input_fn: InputFn = input,
        output_fn: OutputFn = print,
    ) -> None:
        self._registry = registry
        self._input = input_fn
        self._output = output_fn

    def select(self) -> list[HashAlgorithm]:
        """Display the menu and return the algorithms the user chose.

        Repeats until a valid, non-empty selection is entered.

        Returns:
            The selected algorithms, in registry (menu) order.
        """
        algorithms = self._registry.all()
        self._render_menu(algorithms)
        while True:
            raw = self._input("Enter choice: ")
            try:
                return self._parse(raw, algorithms)
            except ValueError as exc:
                self._output(f"Invalid input: {exc} Please try again.\n")

    def _render_menu(self, algorithms: list[HashAlgorithm]) -> None:
        """Print the numbered algorithm menu."""
        self._output("=" * 36)
        self._output("Select hash algorithms")
        for index, algorithm in enumerate(algorithms, start=1):
            self._output(f"{index:>2}  {algorithm.name}")
        self._output(f"{len(algorithms) + 1:>2}  Select All")
        self._output("=" * 36)
        self._output("Single number, or several separated by spaces/commas.")

    def _parse(
        self, raw: str, algorithms: list[HashAlgorithm]
    ) -> list[HashAlgorithm]:
        """Parse a raw input line into a list of algorithms.

        Raises:
            ValueError: If the input is empty or contains an invalid token.
        """
        select_all_index = len(algorithms) + 1
        tokens = [token for token in raw.replace(",", " ").split() if token]
        if not tokens:
            raise ValueError("no selection made.")

        indices: list[int] = []
        for token in tokens:
            if not token.isdigit():
                raise ValueError(f"'{token}' is not a number.")
            index = int(token)
            if index == select_all_index:
                return list(algorithms)
            if not 1 <= index <= len(algorithms):
                raise ValueError(f"'{index}' is out of range.")
            indices.append(index)

        # Preserve menu order and drop duplicates.
        chosen = sorted(set(indices))
        return [algorithms[i - 1] for i in chosen]
