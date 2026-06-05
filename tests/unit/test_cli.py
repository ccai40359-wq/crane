from click.testing import CliRunner

from crane import settings
from crane.cli import main


def invoke_minimal(env=None, args=None):
    runner = CliRunner()
    return runner.invoke(
        main,
        [
            "--url",
            "http://rancher.example",
            "--access-key",
            "access",
            "--secret-key",
            "secret",
            "--env",
            "env-id",
            "--new-image",
            "registry.example/app:new",
            *(args or []),
        ],
        env=env or {},
    )


def stub_deployment_flow(mocker):
    load_from_settings = mocker.patch("crane.models.Deployment.load_from_settings")
    dispatch = mocker.patch("crane.cli.hooks.dispatch")
    upgrade = mocker.patch("crane.cli.upgrade")
    return load_from_settings, dispatch, upgrade


def test_stack_defaults_to_gitlab_project_name(mocker):
    load_from_settings, dispatch, upgrade = stub_deployment_flow(mocker)

    result = invoke_minimal(env={"CI_PROJECT_NAME": "gitlab-stack"})

    assert result.exit_code == 0, result.output
    assert settings["stack"] == "gitlab-stack"
    load_from_settings.assert_called_once()
    dispatch.assert_any_call("before_upgrade")
    dispatch.assert_any_call("after_upgrade_success")
    upgrade.assert_called_once()


def test_explicit_stack_overrides_gitlab_project_name(mocker):
    stub_deployment_flow(mocker)

    result = invoke_minimal(
        env={"CI_PROJECT_NAME": "gitlab-stack"},
        args=["--stack", "explicit-stack"],
    )

    assert result.exit_code == 0, result.output
    assert settings["stack"] == "explicit-stack"


def test_stack_is_still_required_without_gitlab_project_name(mocker):
    stub_deployment_flow(mocker)

    result = invoke_minimal()

    assert result.exit_code == 2
    assert "Missing option '--stack'" in result.output
