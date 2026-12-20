"""
toolbox/errors.py

Defines ToolboxError, the single error type raised by every tool in the
toolbox package.

Why one error type?
    Scripts that call the toolbox only need one try/except block:

        from toolbox import calculator, ToolboxError

        try:
            result = calculator.divide(10, 0)
        except ToolboxError as error:
            print(error)          # "Cannot divide by zero."

    Every message is written to be shown directly to a user (or passed to
    an AI model), so callers never have to translate technical errors.
"""


class ToolboxError(Exception):
    """
    Error raised when a toolbox function receives invalid input or cannot
    complete its task (e.g. dividing by zero, an unknown timezone, a
    password length that is too short).

    Inputs:
        message (str): A clear, human-readable explanation of what went wrong.

    Output:
        An exception object. str(error) returns the message.
    """
