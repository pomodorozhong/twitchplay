from twitchplay.chat import ChatMessage
from twitchplay.chat.twitch import TwitchChat, parse_irc_line


def test_parse_privmsg_keeps_colons_in_text():
    prefix, command, params = parse_irc_line(":bob!bob@bob.tmi.twitch.tv PRIVMSG #chan :hi :) there")
    assert prefix == "bob!bob@bob.tmi.twitch.tv"
    assert command == "PRIVMSG"
    assert params == ["#chan", "hi :) there"]


def test_parse_skips_tags_and_handles_no_prefix():
    assert parse_irc_line("@badge=1 :tmi.twitch.tv 001 justinfan1 :Welcome")[1:] == ("001", ["justinfan1", "Welcome"])
    assert parse_irc_line("PING :tmi.twitch.tv") == ("", "PING", ["tmi.twitch.tv"])


class FakeSocket:
    def __init__(self):
        self.sent = []

    def setblocking(self, flag):
        pass

    def sendall(self, data):
        self.sent.append(data)


def test_handle_line_returns_messages_and_answers_server():
    chat = TwitchChat("#SomeChannel")
    chat._sock = FakeSocket()
    assert chat.channel == "somechannel"
    assert chat._handle_line(":amy!amy@amy PRIVMSG #somechannel :up") == ChatMessage("amy", "up")
    assert chat._handle_line("PING :tmi.twitch.tv") is None
    assert chat._handle_line(":tmi.twitch.tv 001 justinfan1 :Welcome") is None
    assert chat._sock.sent == [b"PONG :tmi.twitch.tv\r\n", b"JOIN #somechannel\r\n"]
