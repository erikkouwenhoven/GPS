from abc import ABC
from Comm.Messages.nmea_sentence import NMEASentence


class NMEAMessage(ABC):

# niet echt verplichte class variabelen, helaas
    SENTENCE_ID = b''
    Coding: list[str] = []

    def __init__(self, line: bytes):
        self.msg = NMEASentence(line)
