from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

from reldoc.console.data.DoctorCommand import DoctorCommand
from reldoc.console.data.ETLCommand import ETLCommand
from reldoc.console.data.SchemaMongoCommand import SchemaMongoCommand
from reldoc.console.data.SchemaSqlCommand import SchemaSqlCommand
from reldoc.console.data.VerifyCommand import VerifyCommand
from reldoc.console.Kernel import Kernel
from reldoc.console.measure.AnswersCommand import AnswersCommand
from reldoc.console.measure.BenchConcurrencyCommand import BenchConcurrencyCommand
from reldoc.console.measure.BenchImprovementsCommand import BenchImprovementsCommand
from reldoc.console.measure.BenchIndexesCommand import BenchIndexesCommand
from reldoc.console.measure.StorageCommand import StorageCommand
from reldoc.console.measure.SummaryCommand import SummaryCommand
from reldoc.console.measure.TimeCommand import TimeCommand
from reldoc.console.tuning.OptimizeCommand import OptimizeCommand
from reldoc.console.tuning.PlansCommand import PlansCommand
from reldoc.extras.console.measure.BenchBatchesCommand import BenchBatchesCommand
from reldoc.extras.console.measure.BenchIngestCommand import BenchIngestCommand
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
    SchemaSqlCommand(),
    SchemaMongoCommand(),
    OptimizeCommand(),
    PlansCommand(),
    StorageCommand(),
    PreflightCommand(),
    BenchBatchesCommand(),
    BenchIngestCommand(),
    SettleCommand(),
    TimeCommand(),
    AnswersCommand(),
    SummaryCommand(),
    BenchConcurrencyCommand(),
    BenchIndexesCommand(),
    BenchImprovementsCommand(),
    LostUpdateCommand(),
)


def run() -> NoReturn:
    raise SystemExit(Kernel(COMMANDS).run())
