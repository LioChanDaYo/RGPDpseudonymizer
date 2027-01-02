"""Processing screen with progress display and entity summary.

Shows file processing progress with three phases, spaCy model download
if needed, entity summary after completion, and navigation to results.
"""

from __future__ import annotations

import functools
import os
from typing import TYPE_CHECKING

from PySide6.QtCore import QEvent, Qt, QThreadPool
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gdpr_pseudonymizer.gui.accessibility.focus_manager import (
    setup_focus_order_processing,
)
from gdpr_pseudonymizer.gui.i18n import qarg
from gdpr_pseudonymizer.gui.widgets.step_indicator import StepMode
from gdpr_pseudonymizer.utils.file_handler import SPREADSHEET_SUFFIXES
from gdpr_pseudonymizer.utils.logger import get_logger

if TYPE_CHECKING:
    from gdpr_pseudonymizer.gui.main_window import MainWindow
    from gdpr_pseudonymizer.gui.workers.detection_worker import (
        DetectionResult,
        DetectionWorker,
    )
    from gdpr_pseudonymizer.gui.workers.model_manager import ModelDownloadWorker
    from gdpr_pseudonymizer.gui.workers.processing_worker import GUIProcessingResult

logger = get_logger(__name__)

# Story 23.5 (QA, REL-235-01): the signals after which a worker sends nothing
_LAST_SIGNALS = ("finished", "error", "model_downloaded", "model_download_error")


class ProcessingScreen(QWidget):
    """Screen showing document processing progress and entity summary."""

    def __init__(self, main_window: MainWindow) -> None:
        super().__init__(main_window)
        self._main_window = main_window
        self._result: GUIProcessingResult | None = None
        self._detection_result: DetectionResult | None = None
        # Story 11.4: the running detection worker, whose passphrase flag
        # _on_error reads
        self._current_worker: DetectionWorker | None = None
        self._file_path = ""
        self._db_path = ""
        self._passphrase = ""
        self._is_processing = False
        # Story 23.5: the number of the analysis the screen shows. Each signal
        # carries the number of its analysis; one of an earlier analysis
        # (cancelled, or replaced by another document) is ignored.
        self._run_id = 0
        # Story 23.5: the model download of the analysis, kept so that its
        # signals, bound to the analysis's number, reach the screen
        self._download_worker: ModelDownloadWorker | None = None
        # Story 23.5 (QA, REL-235-01): the running worker of each dropped
        # analysis, by its number, with its database, kept until its last
        # signal has been handled (_end_dropped): its signals are delivered
        # through the worker, so the worker must outlive them
        self._dropped_workers: dict[
            int, tuple[DetectionWorker | ModelDownloadWorker, str]
        ] = {}

        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 24, 40, 24)
        layout.setSpacing(16)

        # File info header
        self._file_header = QLabel("")
        self._file_header.setStyleSheet("font-size: 16px; font-weight: bold;")
        self._file_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._file_header)

        self._file_info = QLabel("")
        self._file_info.setObjectName("secondaryLabel")
        self._file_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._file_info)

        layout.addSpacing(16)

        # Progress area
        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimum(0)
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        # Accessibility support (AC2 - Task 3.5)
        self._progress_bar.setAccessibleName(self.tr("Progression de l'analyse"))
        self._progress_bar.setAccessibleDescription(
            self.tr(
                "Barre de progression indiquant l'avancement de la détection des entités"
            )
        )
        layout.addWidget(self._progress_bar)

        self._phase_label = QLabel()
        self._phase_label.setObjectName("secondaryLabel")
        self._phase_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._phase_label)

        self._time_estimate_label = QLabel("")
        self._time_estimate_label.setObjectName("secondaryLabel")
        self._time_estimate_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._time_estimate_label.setStyleSheet("font-size: 11px; font-style: italic;")
        layout.addWidget(self._time_estimate_label)

        layout.addSpacing(16)

        # Story 22.1: the spreadsheet warning (hidden but for a .xlsx or .csv),
        # styled as the warning panel below
        self._sheet_panel = QWidget()
        self._sheet_panel.setObjectName("warningPanel")
        sheet_layout = QVBoxLayout(self._sheet_panel)
        sheet_layout.setContentsMargins(16, 16, 16, 16)

        self._sheet_label = QLabel()
        self._sheet_label.setWordWrap(True)
        self._sheet_label.setObjectName("warningLabel")
        self._sheet_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sheet_layout.addWidget(self._sheet_label)

        self._sheet_panel.setVisible(False)
        layout.addWidget(self._sheet_panel)

        # Entity summary panel (hidden until processing completes)
        self._summary_panel = QWidget()
        summary_layout = QVBoxLayout(self._summary_panel)
        summary_layout.setContentsMargins(16, 16, 16, 16)

        self._summary_label = QLabel("")
        self._summary_label.setWordWrap(True)
        self._summary_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._summary_label.setStyleSheet("font-size: 14px;")
        summary_layout.addWidget(self._summary_label)

        self._summary_panel.setVisible(False)
        layout.addWidget(self._summary_panel)

        # Warning panel for zero entities (hidden by default)
        self._warning_panel = QWidget()
        self._warning_panel.setObjectName("warningPanel")
        warning_layout = QVBoxLayout(self._warning_panel)
        warning_layout.setContentsMargins(16, 16, 16, 16)

        self._warning_label = QLabel()
        self._warning_label.setWordWrap(True)
        self._warning_label.setObjectName("warningLabel")
        self._warning_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning_layout.addWidget(self._warning_label)

        self._warning_panel.setVisible(False)
        layout.addWidget(self._warning_panel)

        layout.addStretch()

        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self._cancel_btn = QPushButton()
        self._cancel_btn.setObjectName("secondaryButton")
        self._cancel_btn.clicked.connect(self._on_cancel)
        # Accessibility support (AC2 - Task 4.2)
        self._cancel_btn.setAccessibleName(self.tr("Annuler le traitement"))
        self._cancel_btn.setAccessibleDescription(
            self.tr("Annule le traitement en cours et retourne à l'écran d'accueil")
        )
        btn_layout.addWidget(self._cancel_btn)

        self._continue_btn = QPushButton()
        self._continue_btn.clicked.connect(self._on_continue)
        self._continue_btn.setVisible(False)
        # Accessibility support (AC2 - Task 4.2)
        self._continue_btn.setAccessibleName(self.tr("Continuer vers la validation"))
        self._continue_btn.setAccessibleDescription(
            self.tr("Passe à l'étape de validation des entités détectées")
        )
        btn_layout.addWidget(self._continue_btn)

        layout.addLayout(btn_layout)

        # Set all translatable text
        self.retranslateUi()

        # Configure keyboard navigation
        setup_focus_order_processing(self)

    def retranslateUi(self) -> None:
        """Re-set all translatable UI text."""
        self._phase_label.setText(self.tr("En attente..."))
        self._warning_label.setText(
            self.tr(
                "Aucun nom détecté. Un nom peut malgré tout échapper à la "
                "détection, en particulier un prénom seul dans un texte court : "
                "relisez le texte à l'étape suivante. Pour ajouter un nom "
                "oublié : sélectionnez-le, clic droit, « Ajouter comme entité », "
                "puis « Personne » ou le type voulu."
            )
        )
        self._sheet_label.setText(
            self.tr(
                "Attention : les tableurs (.xlsx, .csv) ne seront plus acceptés "
                "à partir de la version 3.0. Un nom seul dans une cellule peut "
                "rester en clair : vérifiez à la main chaque fichier produit."
            )
        )
        self._cancel_btn.setText(self.tr("Annuler"))
        self._continue_btn.setText(self.tr("Continuer ▶"))

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.LanguageChange:
            self.retranslateUi()
        super().changeEvent(event)

    def start_processing(
        self,
        file_path: str,
        db_path: str,
        passphrase: str,
    ) -> None:
        """Begin processing a document.

        Args:
            file_path: Path to document to process.
            db_path: Path to mapping database.
            passphrase: Database passphrase.
        """
        # Story 23.5: a new analysis; the earlier one changes nothing from now on
        self._drop_analysis()
        self._file_path = file_path
        self._db_path = db_path
        self._passphrase = passphrase
        self._result = None
        self._is_processing = True

        # Reset UI
        self._progress_bar.setValue(0)
        self._phase_label.setText(self.tr("Initialisation..."))
        self._summary_panel.setVisible(False)
        self._warning_panel.setVisible(False)
        self._continue_btn.setVisible(False)
        # Story 22.1: the spreadsheet warning, from the start
        self._sheet_panel.setVisible(
            os.path.splitext(file_path)[1].lower() in SPREADSHEET_SUFFIXES
        )
        self._cancel_btn.setEnabled(True)

        # File info
        filename = os.path.basename(file_path)
        self._file_header.setText(filename)

        try:
            size_bytes = os.path.getsize(file_path)
            size_str = _format_file_size(size_bytes)
            time_est = max(1, size_bytes // 5000)
            self._file_info.setText(f"{size_str}")
            self._time_estimate_label.setText(
                qarg(self.tr("Temps estimé : ~%1s"), str(time_est))
            )
        except OSError:
            self._file_info.setText("")
            self._time_estimate_label.setText("")

        # Step indicator
        self._main_window.step_indicator.set_mode(StepMode.SINGLE)
        self._main_window.step_indicator.set_step(1)

        # Check spaCy model and start processing
        self._check_model_and_process()

    def _drop_analysis(self) -> None:
        """Story 23.5: end the current analysis for this screen. Its later
        signals carry an older number and are ignored; its result is dropped.
        Its running worker is kept until its last signal has been handled
        (_end_dropped; QA, REL-235-01)."""
        worker = (
            self._current_worker
            if self._current_worker is not None
            else self._download_worker
        )
        if worker is not None:
            self._dropped_workers[self._run_id] = (worker, self._db_path)
        self._run_id += 1
        self._detection_result = None
        self._current_worker = None
        self._download_worker = None
        self._is_processing = False

    def _is_stale(self, run_id: int | None, signal: str) -> bool:
        """Whether a signal comes from an analysis that is not the current one.

        ``None`` is a direct call and counts as the current analysis. A stale
        signal is logged with the numbers only (Story 23.5, as Story 10.14's
        batch does).
        """
        if run_id is None or run_id == self._run_id:
            return False
        logger.warning(
            "processing_stale_signal_ignored",
            signal=signal,
            run_id=run_id,
            current_run_id=self._run_id,
        )
        if signal in _LAST_SIGNALS:
            self._end_dropped(run_id, signal)
        return True

    def _end_dropped(self, run_id: int, signal: str) -> None:
        """Story 23.5 (QA, REL-235-01 and REQ-235-02): the last signal of a
        dropped analysis's worker has been handed to the screen, so the
        worker is let go. A refusal of its passphrase still forgets the
        remembered passphrase, silently, as it did before the analysis was
        dropped."""
        dropped = self._dropped_workers.pop(run_id, None)
        if dropped is None:
            return
        worker, db_path = dropped
        cached = self._main_window.cached_passphrase
        if (
            signal == "error"
            and getattr(worker, "is_passphrase_error", False)
            and cached is not None
            and cached[0] == db_path
        ):
            self._main_window.cached_passphrase = None

    def _check_model_and_process(self) -> None:
        """Check if spaCy model is installed, download if needed, then process."""
        from gdpr_pseudonymizer.gui.workers.model_manager import ModelManager

        if ModelManager.is_model_installed():
            self._start_processing_worker()
        else:
            self._download_model_then_process()

    def _download_model_then_process(self) -> None:
        """Download spaCy model, then start processing on success."""
        from gdpr_pseudonymizer.gui.workers.model_manager import ModelDownloadWorker

        # Story 23.5: every signal carries the number of its analysis
        run_id = self._run_id
        worker = ModelDownloadWorker()
        worker.signals.progress.connect(
            functools.partial(self._on_progress, run_id=run_id)
        )
        worker.signals.finished.connect(
            functools.partial(self._on_model_downloaded, run_id=run_id)
        )
        worker.signals.error.connect(
            functools.partial(self._on_model_download_error, run_id=run_id)
        )

        self._download_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _on_model_downloaded(self, _result: object, run_id: int | None = None) -> None:
        """Model downloaded successfully — start processing."""
        if self._is_stale(run_id, "model_downloaded"):
            return
        self._download_worker = None
        self._start_processing_worker()

    def _on_model_download_error(
        self, error_msg: str, run_id: int | None = None
    ) -> None:
        """Model download failed — show error and return to home."""
        if self._is_stale(run_id, "model_download_error"):
            return
        self._download_worker = None
        self._is_processing = False
        from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog

        ConfirmDialog.informational(
            self.tr("Erreur de téléchargement"),
            error_msg,
            parent=self._main_window,
        ).exec()
        self._main_window.navigate_to("home")

    def _start_processing_worker(self) -> None:
        """Launch the detection worker (Phase 1 only)."""
        from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionWorker

        theme = self._main_window.config.get("default_theme", "neutral")
        worker = DetectionWorker(
            file_path=self._file_path,
            db_path=self._db_path,
            passphrase=self._passphrase,
            theme=theme,
        )
        # Story 23.5: every signal carries the number of its analysis
        run_id = self._run_id
        worker.signals.progress.connect(
            functools.partial(self._on_progress, run_id=run_id)
        )
        worker.signals.finished.connect(
            functools.partial(self._on_finished, run_id=run_id)
        )
        worker.signals.error.connect(functools.partial(self._on_error, run_id=run_id))

        self._current_worker = worker
        QThreadPool.globalInstance().start(worker)

    def _on_progress(self, percent: int, phase: str, run_id: int | None = None) -> None:
        """Update progress bar and phase label."""
        if self._is_stale(run_id, "progress"):
            return
        if percent >= 0:
            self._progress_bar.setMaximum(100)
            self._progress_bar.setValue(percent)
        else:
            # Indeterminate
            self._progress_bar.setMaximum(0)
        self._phase_label.setText(phase)

    def _on_finished(self, result: object, run_id: int | None = None) -> None:
        """Detection completed successfully."""
        from gdpr_pseudonymizer.gui.workers.detection_worker import DetectionResult

        if self._is_stale(run_id, "finished"):
            return
        if not isinstance(result, DetectionResult):
            return

        self._detection_result = result
        self._current_worker = None
        self._is_processing = False

        # Update progress to 100%
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(100)
        self._phase_label.setText(self.tr("Analyse terminée"))
        self._time_estimate_label.setText("")

        # Show entity summary
        n_entities = len(result.detected_entities)
        if n_entities == 0:
            self._warning_panel.setVisible(True)
        else:
            counts = result.entity_type_counts
            persons = counts.get("PERSON", 0)
            locations = counts.get("LOCATION", 0)
            orgs = counts.get("ORG", 0)
            # Story 19.1: one text per count, a count of 1 in the singular
            if persons == 1:
                persons_text = self.tr("%1 nom de personne")
            else:
                persons_text = self.tr("%1 noms de personnes")
            if locations == 1:
                locations_text = self.tr("%1 lieu")
            else:
                locations_text = self.tr("%1 lieux")
            if orgs == 1:
                orgs_text = self.tr("%1 organisation")
            else:
                orgs_text = self.tr("%1 organisations")
            self._summary_label.setText(
                qarg(
                    self.tr(
                        "Nous avons trouvé <b>%1</b>, <b>%2</b> et <b>%3</b> "
                        "dans votre document."
                    ),
                    qarg(persons_text, str(persons)),
                    qarg(locations_text, str(locations)),
                    qarg(orgs_text, str(orgs)),
                )
            )
            self._summary_panel.setVisible(True)

        # Show continue button
        self._continue_btn.setVisible(True)
        self._cancel_btn.setEnabled(True)

    def _on_error(self, error_msg: str, run_id: int | None = None) -> None:
        """Processing failed — show error and return to home."""
        if self._is_stale(run_id, "error"):
            return
        self._is_processing = False
        # Story 11.4: forget a refused cached passphrase (flag-based, as the
        # database screen does), so the next document asks again
        is_passphrase_error = (
            self._current_worker is not None
            and self._current_worker.is_passphrase_error
        )
        self._current_worker = None
        cached = self._main_window.cached_passphrase
        if is_passphrase_error and cached is not None and cached[0] == self._db_path:
            self._main_window.cached_passphrase = None
        self._progress_bar.setMaximum(100)
        self._progress_bar.setValue(0)
        self._phase_label.setText(self.tr("Erreur"))

        from gdpr_pseudonymizer.gui.widgets.confirm_dialog import ConfirmDialog

        ConfirmDialog.informational(
            self.tr("Erreur de traitement"),
            error_msg,
            parent=self._main_window,
        ).exec()
        self._main_window.navigate_to("home")

    def _on_cancel(self) -> None:
        """Cancel processing and return to home."""
        # Story 23.5: the analysis is dropped; its later signals are ignored
        # and its result cleared, so nothing of it reaches the review
        self._drop_analysis()
        self._main_window.navigate_to("home")
        self._main_window.step_indicator.set_step(0)

    def _on_continue(self) -> None:
        """Navigate to validation screen with detection result."""
        if self._detection_result is None:
            return

        # Get the validation screen and start validation
        val_idx = self._main_window._screens.get("validation")
        if val_idx is not None:
            widget = self._main_window.stack.widget(val_idx)
            from gdpr_pseudonymizer.gui.screens.validation import ValidationScreen

            if isinstance(widget, ValidationScreen):
                widget.start_validation(self._detection_result)
        self._main_window.navigate_to("validation")

    # -- Test accessors --

    @property
    def progress_bar(self) -> QProgressBar:
        return self._progress_bar

    @property
    def phase_label(self) -> QLabel:
        return self._phase_label

    @property
    def summary_panel(self) -> QWidget:
        return self._summary_panel

    @property
    def summary_label(self) -> QLabel:
        return self._summary_label

    @property
    def warning_panel(self) -> QWidget:
        return self._warning_panel

    @property
    def sheet_panel(self) -> QWidget:
        return self._sheet_panel

    @property
    def sheet_label(self) -> QLabel:
        return self._sheet_label

    @property
    def continue_button(self) -> QPushButton:
        return self._continue_btn

    @property
    def cancel_button(self) -> QPushButton:
        return self._cancel_btn

    @property
    def is_processing(self) -> bool:
        return self._is_processing


def _format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable French format."""
    if size_bytes < 1024:
        return f"{size_bytes} o"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} Ko"
    return f"{size_bytes / (1024 * 1024):.1f} Mo"
