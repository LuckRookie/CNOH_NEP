import typer
from CNOH_NEP.param_test import main as test_main
import hydra
import omegaconf
from CNOH_NEP.common import CNOHNEP_PROJECT_ROOT
app = typer.Typer()

# @app.callback(invoke_without_command=True)
# def main():
#     print("Hello from cnoh-nep!")

@app.command()
def test(cfg):
    test_main(cfg=cfg)

if __name__ == "__main__":
    app()
