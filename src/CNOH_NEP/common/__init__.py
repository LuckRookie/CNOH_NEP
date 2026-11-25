import os
from pathlib import Path
from typing import Optional
import datetime

def print_with_time(*args, **kwargs):
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{current_time}]", *args, **kwargs)

def get_env(env_name: str, default: Optional[str] = None) -> str:
    """
    Safely read an environment variable.
    Raises errors if it is not defined or it is empty.

    :param env_name: the name of the environment variable
    :param default: the default (optional) value for the environment variable

    :return: the value of the environment variable
    """
    if env_name not in os.environ:
        if default is None:
            raise KeyError(
                f"{env_name} not defined and no default value is present!")
        return default

    env_value: str = os.environ[env_name]
    if not env_value:
        if default is None:
            raise ValueError(
                f"{env_name} has yet to be configured and no default value is present!"
            )
        return default

    return env_value

CNOHNEP_PROJECT_ROOT: Path = Path(get_env("CNOHNEP_PROJECT_ROOT"))
assert (
    CNOHNEP_PROJECT_ROOT.exists()
), "You must configure the MOLSABC_PROJECT_ROOT environment variable in a .env file!"


