"""Console: the `reldoc` command (the entry point in pyproject.toml, `[project.scripts]`).

What: `run()` hands the terminal to the `Kernel`, which picks one of the `COMMANDS` and runs it.
Why: the commands only translate arguments into calls and results into text; the work is in
the layers below, so it can be tested and reused without the terminal.

To add a command: create it in a subpackage and add it to `COMMANDS`.

- `Kernel`: parses the terminal, loads the settings, configures logging, runs the command.
- `CommandBase`: what every command declares (name, help, arguments) and implements (`run`).
- `data/`, `measure/`, `tuning/`: the commands, by purpose.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from reldoc.console.data.DoctorCommand import DoctorCommand
from reldoc.console.data.ETLCommand import ETLCommand
from reldoc.console.data.SampleCheckCommand import SampleCheckCommand
from reldoc.console.data.SchemaSqlCommand import SchemaSqlCommand
from reldoc.console.data.VerifyCommand import VerifyCommand
from reldoc.console.Kernel import Kernel
from reldoc.console.measure.BenchAnalyticsCommand import BenchAnalyticsCommand
from reldoc.console.measure.BenchConcurrencyCommand import BenchConcurrencyCommand
from reldoc.console.measure.BenchImprovementsCommand import BenchImprovementsCommand
from reldoc.console.measure.BenchIndexesCommand import BenchIndexesCommand
from reldoc.console.measure.BenchIngestCommand import BenchIngestCommand
from reldoc.console.measure.BenchThresholdsCommand import BenchThresholdsCommand
from reldoc.console.measure.LostUpdateCommand import LostUpdateCommand
from reldoc.console.measure.PreflightCommand import PreflightCommand
from reldoc.console.measure.SettleCommand import SettleCommand
from reldoc.console.measure.StorageCommand import StorageCommand
from reldoc.console.tuning.IndexesCommand import IndexesCommand
from reldoc.console.tuning.OptimizeCommand import OptimizeCommand
from reldoc.console.tuning.PlansCommand import PlansCommand

if TYPE_CHECKING:
    from reldoc.console.CommandBase import CommandBase

__all__ = ["COMMANDS", "run"]

COMMANDS: tuple[CommandBase, ...] = (
    DoctorCommand(),
    ETLCommand(),
    VerifyCommand(),
    SampleCheckCommand(),
    SchemaSqlCommand(),
    IndexesCommand(),
    OptimizeCommand(),
    PlansCommand(),
    StorageCommand(),
    PreflightCommand(),
    BenchIngestCommand(),
    BenchThresholdsCommand(),
    SettleCommand(),
    BenchConcurrencyCommand(),
    BenchAnalyticsCommand(),
    BenchIndexesCommand(),
    BenchImprovementsCommand(),
    LostUpdateCommand(),
)


def run() -> NoReturn:
    raise SystemExit(Kernel(COMMANDS).run())
