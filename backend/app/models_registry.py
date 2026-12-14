"""Import every ORM module so Base.metadata is complete (Alembic, schema tests)."""

from app.modules.ai import models as ai_models
from app.modules.anatomy import models as anatomy_models
from app.modules.audit import models as audit_models
from app.modules.feedback import models as feedback_models
from app.modules.models3d import models as models3d_models
from app.modules.progress import models as progress_models
from app.modules.quiz import models as quiz_models
from app.modules.users import models as users_models

__all__ = [
    "ai_models",
    "anatomy_models",
    "audit_models",
    "feedback_models",
    "models3d_models",
    "progress_models",
    "quiz_models",
    "users_models",
]
