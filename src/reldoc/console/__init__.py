"""Console: the `reldoc` command (the entry point in pyproject.toml, `[project.scripts]`).

What: `run()` hands the terminal to the `Kernel`, which picks one of the `COMMANDS` and runs it.
Why: the commands only translate arguments into calls and results into text; the work is in
the layers below, so it can be tested and reused without the terminal.

To add a command: create it in a subpackage and add it to `COMMANDS`.

- `Kernel`: parses the terminal, loads the settings, configures logging, runs the command.
- `CommandBase`: what every command declares (name, help, arguments) and implements (`run`).
- `data/`, `measure/`, `tuning/`: the commands, by purpose. The commands of the extras live in
  `reldoc.extras.console` and are registered here too: the console is the only part of the core
  that may know the extras.

Its supporting types live in `abstracts/`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from reldoc.console.data.DoctorCommand import DoctorCommand
from reldoc.console.data.ETLCommand import ETLCommand
from reldoc.console.data.SchemaSqlCommand import SchemaSqlCommand
from reldoc.console.data.VerifyCommand import VerifyCommand
from reldoc.console.Kernel import Kernel
from reldoc.console.measure.AnswersCommand import AnswersCommand
from reldoc.console.measure.BenchConcurrencyCommand import BenchConcurrencyCommand
from reldoc.console.measure.BenchImprovementsCommand import BenchImprovementsCommand
from reldoc.console.measure.BenchIndexesCommand import BenchIndexesCommand
from reldoc.console.measure.FiguresCommand import FiguresCommand
from reldoc.console.measure.StorageCommand import StorageCommand
from reldoc.console.measure.SummaryCommand import SummaryCommand
from reldoc.console.measure.TimeCommand import TimeCommand
from reldoc.console.tuning.IndexesCommand import IndexesCommand
from reldoc.console.tuning.OptimizeCommand import OptimizeCommand
from reldoc.console.tuning.PlansCommand import PlansCommand
from reldoc.extras.console.data.SampleCheckCommand import SampleCheckCommand
from reldoc.extras.console.measure.BenchIngestCommand import BenchIngestCommand
from reldoc.extras.console.measure.BenchThresholdsCommand import BenchThresholdsCommand
from reldoc.extras.console.measure.IndexBuildsCommand import IndexBuildsCommand
from reldoc.extras.console.measure.LostUpdateCommand import LostUpdateCommand
from reldoc.extras.console.measure.PreflightCommand import PreflightCommand
from reldoc.extras.console.measure.SettleCommand import SettleCommand

if TYPE_CHECKING:
    from reldoc.console.abstracts.CommandBase import CommandBase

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
    TimeCommand(),
    AnswersCommand(),
    SummaryCommand(),
    FiguresCommand(),
    BenchConcurrencyCommand(),
    BenchIndexesCommand(),
    IndexBuildsCommand(),
    BenchImprovementsCommand(),
    LostUpdateCommand(),
)


def run() -> NoReturn:
    raise SystemExit(Kernel(COMMANDS).run())
