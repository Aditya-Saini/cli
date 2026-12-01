import pytest

from httpie.manager.cli import COMMANDS, parser


PLUGIN_ACTIONS = ['install', 'upgrade', 'uninstall']


def subcommand_parser(*path):
    current = parser
    for name in path:
        subparsers = next(
            action for action in current._actions
            if action.__class__.__name__ == '_SubParsersAction'
        )
        current = subparsers.choices[name]
    return current


@pytest.mark.parametrize('action', PLUGIN_ACTIONS)
def test_plugin_targets_argument_spec(action):
    spec = COMMANDS['plugins'][action][1]
    assert spec['dest'] == 'targets'
    assert spec['metavar'] == 'TARGET'
    assert spec['help'] == f'targets to {action}'


@pytest.mark.parametrize('action', PLUGIN_ACTIONS)
def test_plugin_targets_help_names_its_own_action(action):
    help_text = subcommand_parser('plugins', action).format_help()
    assert f'targets to {action}' in help_text
    for other in set(PLUGIN_ACTIONS) - {action}:
        assert f'targets to {other}' not in help_text
