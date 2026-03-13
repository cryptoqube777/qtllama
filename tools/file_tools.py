"""File system read/write utilities."""


def read_file(filepath: str, encoding: str = "utf-8") -> str:
    """
    Read a file from disk.

    Args:
        filepath: Absolute or relative path to the file.
        encoding: File encoding. Default utf-8.

    Returns:
        File contents as string or error message.
    """
    try:
        with open(filepath, "r", encoding=encoding) as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"


def write_file(filepath: str, content: str, encoding: str = "utf-8") -> str:
    """
    Write content to a file.

    Args:
        filepath: Path to file to write.
        content: Content to write.
        encoding: File encoding. Default utf-8.

    Returns:
        Success or error message.
    """
    try:
        with open(filepath, "w", encoding=encoding) as f:
            f.write(content)
        return f"Successfully wrote {len(content)} chars to {filepath}"
    except Exception as e:
        return f"Error writing file: {e}"
