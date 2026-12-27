from sqlalchemy.orm import Session

from app.models.vector_cleanup_task import VectorCleanupTask
from app.services.vector_store import delete_document_vectors


def process_vector_cleanup(
    task: VectorCleanupTask,
    db: Session
) -> None:

    task.attempts += 1

    try:
        delete_document_vectors(task.document_id)

        task.status = "completed"
        task.last_error = None

    except Exception as error:
        task.status = "pending"
        task.last_error = str(error)

    db.commit()

def retry_pending_vector_cleanups(
    db: Session
) -> None:

    pending_tasks = (
        db.query(VectorCleanupTask)
        .filter(
            VectorCleanupTask.status == "pending"
        )
        .all()
    )

    for task in pending_tasks:
        process_vector_cleanup(task, db)