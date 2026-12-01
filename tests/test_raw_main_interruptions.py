"""Characterization tests for how ``raw_main`` handles Ctrl-C and ``SystemExit``.

The same handling exists for two stages: while the arguments are parsed and
while the main program runs. These tests pin the behaviour of both stages so
that the shared handling can be refactored safely.
"""
import argparse
from unittest import mock

import pytest

from httpie.core import raw_main
from httpie.status import ExitStatus
from .utils import MockEnvironment


STAGES = ['parse', 'program']

OUTCOMES = [
    # exception, expected exit status, newline written to stderr
    (KeyboardInterrupt, ExitStatus.ERROR_CTRL_C, True),
    (lambda: SystemExit(ExitStatus.ERROR), ExitStatus.ERROR, True),
    (lambda: SystemExit(2), ExitStatus.ERROR, True),
    (lambda: SystemExit(ExitStatus.SUCCESS), ExitStatus.SUCCESS, False),
]


def run_raw_main(stage, exc, extra_args=()):
    parser = mock.Mock(spec=['parse_args'])
    program = mock.Mock(return_value=ExitStatus.SUCCESS)
    if stage == 'parse':
        parser.parse_args.side_effect = exc
    else:
        parser.parse_args.return_value = argparse.Namespace()
        program.side_effect = exc
    env = MockEnvironment()
    with mock.patch('httpie.core.check_updates'):
        status = raw_main(
            parser=parser,
            main_program=program,
            args=['http', *extra_args, 'example.org'],
            env=env,
            use_default_options=False,
        )
    env.stderr.seek(0)
    return status, env.stderr.read(), program


@pytest.mark.parametrize('stage', STAGES)
@pytest.mark.parametrize('make_exc, expected_status, newline', OUTCOMES)
def test_interruption_exit_status(stage, make_exc, expected_status, newline):
    status, stderr, program = run_raw_main(stage, make_exc())
    assert status == expected_status
    assert stderr == ('\n' if newline else '')
    if stage == 'parse':
        program.assert_not_called()


@pytest.mark.parametrize('stage', STAGES)
@pytest.mark.parametrize('make_exc', [KeyboardInterrupt, lambda: SystemExit(2)])
def test_interruption_reraised_with_traceback(stage, make_exc):
    exc = make_exc()
    with pytest.raises(type(exc)):
        run_raw_main(stage, exc, extra_args=['--traceback'])


@pytest.mark.parametrize('stage', STAGES)
def test_successful_system_exit_not_reraised_with_traceback(stage):
    status, stderr, _ = run_raw_main(
        stage, SystemExit(ExitStatus.SUCCESS), extra_args=['--traceback'])
    assert status == ExitStatus.SUCCESS
    assert stderr == ''
