class AgentSecurity:
    MAX_INPUT_LENGTH = 10000

    @classmethod
    def validate_input(cls, text) -> str:
        if not isinstance(text, str):
            raise ValueError("Đầu vào phải là chuỗi văn bản.")

        cleaned = text.strip()

        if not cleaned:
            raise ValueError("Đầu vào không được để trống.")

        if len(cleaned) > cls.MAX_INPUT_LENGTH:
            raise ValueError(
                f"Đầu vào quá dài (tối đa {cls.MAX_INPUT_LENGTH} ký tự)."
            )

        return cleaned
