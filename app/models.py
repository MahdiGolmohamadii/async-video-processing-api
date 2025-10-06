from datetime import datetime
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app import schemas



class Jobs(Base):
    __tablename__ = 'jobs'

    id: Mapped[int] = mapped_column(primary_key=True)
    video_id: Mapped[int] = mapped_column(ForeignKey("videos.id", ondelete='CASCADE'))
    video_parents: Mapped['Videos'] = relationship(back_populates='jobs')
    processed_path: Mapped[str] = mapped_column()

    status: Mapped[schemas.JobStatus] = mapped_column(nullable=False)

class Videos(Base):
    __tablename__ = 'videos'

    id: Mapped[int] = mapped_column(primary_key=True)
    original_name: Mapped[str] = mapped_column(nullable=False, unique=True)
    s3_path: Mapped[str] = mapped_column()

    jobs: Mapped[list['Jobs']] = relationship(back_populates='video_parents', cascade="all, delete-orphan")



