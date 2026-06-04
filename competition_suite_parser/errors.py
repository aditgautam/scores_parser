class ParserError(Exception):
    def __init__(self, code: str, message: str, context: dict | None = None):
        self.code = code
        self.message = message
        self.context = context or {}
        lines = [f"ParserError: {code}", "", message]
        if self.context:
            lines += ["", "Context:"]
            for k, v in self.context.items():
                lines.append(f"  {k}: {v}")
        super().__init__("\n".join(lines))
