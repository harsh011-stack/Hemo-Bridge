from django.core.mail.backends.console import EmailBackend


class PlainConsoleEmailBackend(EmailBackend):
    """Print decoded plain-text messages for local development only."""
    def write_message(self, message):
        self.stream.write("Subject: " + str(message.subject) + "\n")
        self.stream.write("To: " + ", ".join(message.to) + "\n\n")
        self.stream.write(message.body + "\n")
        self.stream.write("-" * 79 + "\n")
