class PipelineInputError(Exception):
    """The file cannot be processed (wrong type, unreadable, missing columns, too big)."""


class DuplicateUploadError(Exception):
    """This exact file (same checksum) was already uploaded for this organization."""

    def __init__(self, dataset_id: int, run_id: int | None) -> None:
        super().__init__(f"This file was already uploaded as dataset {dataset_id}.")
        self.dataset_id = dataset_id
        self.run_id = run_id
