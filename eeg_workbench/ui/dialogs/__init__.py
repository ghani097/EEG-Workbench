# UI Dialogs - lazy imports
def __getattr__(name):
    if name == 'StreamSelectorDialog':
        from .stream_selector import StreamSelectorDialog
        return StreamSelectorDialog
    elif name == 'ASRCalibrationDialog':
        from .asr_calibration import ASRCalibrationDialog
        return ASRCalibrationDialog
    elif name == 'EEGValidationDialog':
        from .eeg_validation import EEGValidationDialog
        return EEGValidationDialog
    elif name == 'EEGValidationCollectorDialog':
        from .eeg_validation import EEGValidationCollectorDialog
        return EEGValidationCollectorDialog
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
