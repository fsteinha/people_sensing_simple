import logging
# -*- coding: utf-8 -*-
"""mqtt_logger.py
    Mqtt Logger
    - Singleton Pattern
    - Logger
"""
import datetime
import logging
import os

from typing import Any

import sys

sys.path.append('../..')

class LevelSpecificHandler(logging.Handler):
    """Handler der verschiedene Formatter für verschiedene Log-Level unterstützt"""
    
    def __init__(self, filename=None):
        super().__init__()
        self.info_formatter = None
        self.default_formatter = None
        
        if filename:
            self.handler = logging.FileHandler(filename)
        else:
            self.handler = logging.StreamHandler()
    
    def setFormatter(self, formatter):
        """Setzt den Standard-Formatter"""
        self.default_formatter = formatter
        self.handler.setFormatter(formatter)
    
    def setInfoFormatter(self, formatter):
        """Setzt einen speziellen Formatter für INFO Level"""
        self.info_formatter = formatter
    
    def emit(self, record):
        """Überschreibt emit um levelspezifische Formatter zu verwenden"""
        # Wähle den richtigen Formatter basierend auf dem Level
        if record.levelno == logging.INFO and self.info_formatter:
            original_formatter = self.handler.formatter
            self.handler.setFormatter(self.info_formatter)
            self.handler.emit(record)
            self.handler.setFormatter(original_formatter)
        else:
            self.handler.emit(record)
    
    def setLevel(self, level):
        self.handler.setLevel(level)
    
    def close(self):
        self.handler.close()
        super().close()

class InfoOnlyFormatter(logging.Formatter):
    """Alternativer Formatter der für INFO nur die Nachricht zeigt"""
    
    def __init__(self, normal_format, info_format="%(message)s"):
        super().__init__()
        self.normal_formatter = logging.Formatter(normal_format)
        self.info_formatter = logging.Formatter(info_format)
    
    def format(self, record):
        if record.levelno == logging.INFO:
            return self.info_formatter.format(record)
        else:
            return self.normal_formatter.format(record)

class SingletonType(type):
    """Metaclass for Singleton pattern"""
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(SingletonType, cls).__call__(*args, **kwargs)
        return cls._instances[cls]

class CLogger(object, metaclass=SingletonType):
    """Singleton Logger"""

    # __metaclass__ = SingletonType   # python 2 Style
    _logger = None
    LOG_LVL_INFO = logging.INFO
    LOG_LVL_DEBUG = logging.DEBUG
    LOG_LVL_WARNING = logging.WARNING
    LOG_LVL_ERROR = logging.ERROR
    
    def __init__(
        self,
        logger_name="Logger",
        logger_dir="./",
        logger_file_size=5 * 1024 * 1024,
        logging_level = logging.INFO,
        logging_frm = "[%(levelname)s,%(filename)s:%(lineno)s] %(message)s",
        logger_start_string = "**** Start logging"
    ):
        """Central logger class as singleton

        Args:
            logger_name (str, optional): name of logger. Defaults to "mqtt".
            logger_dir (str, optional): dir for writting. Defaults to "/var/log".
            logger_file_size (_type_, optional): max size of log file. Defaults to 5*1024*1024.
        """ """"""
        self.logger_name = logger_name
        self.logger_dir = logger_dir
        self.logger_file_size = logger_file_size
        self.logging_level = logging_level
        self.logging_frm = logging_frm
        
        self._logger = logging.getLogger(self.logger_name)
        self._logger.setLevel(self.logging_level)
        
        # Formatter für Console-Output
        combo_formatter = InfoOnlyFormatter(self.logging_frm, "%(message)s")
        
        # Nur StreamHandler - KEINE Dateien!
        streamHandler = logging.StreamHandler()
        streamHandler.setFormatter(combo_formatter)
        
        self._logger.addHandler(streamHandler)
        self._logger.info(logger_start_string)
        
    def set_logging_level(self, level):
        """Set logging level

        Args:
            level (int): logging level
        """
        self.logging_level = level
        if self._logger:
            self._logger.setLevel(level)

    def get_logger(self) -> Any:
        """returns intern logger instance

        Returns:
            logging.Logger: logger instance
        """
        return self._logger
    
    def info(self, str):
        """ info logging """
        self._logger.info(str, stacklevel=2)     
    
    def debug(self, str):
        """ debug logging """
        self._logger.debug(str, stacklevel=2)     

    def warning(self, str):
        """ warning logging """
        self._logger.warning(str, stacklevel=2)     

    def error(self, str):
        """ error logging """
        self._logger.error(str, stacklevel=2)     

    def critical(self, str):
        """ critcal logging """
        self._logger.critical(str, stacklevel=2)   
        
# a simple usecase
if __name__ == "__main__":
    logger = CLogger(logger_file_size=512, logging_level=logging.DEBUG)
    logger.info("Dies ist eine INFO Nachricht ohne Format")
    logger.debug("Dies ist eine DEBUG Nachricht mit Format")
    logger.warning("Dies ist eine WARNING Nachricht mit Format")
    logger.error("Dies ist eine ERROR Nachricht mit Format")
    logger.critical("Dies ist eine CRITICAL Nachricht mit Format")
    