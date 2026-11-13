import os
from contextlib import contextmanager
from collections.abc import Iterator, Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


class DatabaseManager:
    def __init__(self):
        load_dotenv()

        self.engine = create_engine(
            os.environ["DATABASE_URL"],
            pool_pre_ping=True,
        )

        self.session_factory = sessionmaker(bind=self.engine)

    @contextmanager
    def transaction(self) -> Generator[Session, None, None]:
        with self.session_factory.begin() as session:
            yield session