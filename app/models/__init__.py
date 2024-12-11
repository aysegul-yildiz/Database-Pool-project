from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User
from .session import Session
from .book import Book
from .educationalSession import EducationalSession

