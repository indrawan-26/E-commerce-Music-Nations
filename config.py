import os

class Config:
    SECRET_KEY = 'secret_key_for_session_management'
    SQLALCHEMY_DATABASE_URI = 'mysql+mysqlconnector://root:@localhost/sonic_nation'
    SQLALCHEMY_TRACK_MODIFICATIONS = False