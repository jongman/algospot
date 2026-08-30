import errno
import io
import json
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import sandbox_runner


class SandboxRunnerTest(unittest.TestCase):
    def test_exec_enomem_is_reported_as_memory_limit(self):
        args = SimpleNamespace(
            command=['/work/submission'],
            input=None,
            wall_seconds=1.0,
            cpu_seconds=1,
            memory_bytes=128 * 1024 * 1024,
            file_bytes=1024,
            output_bytes=1024,
            processes=1,
            open_files=64,
            no_address_space_limit=False,
        )
        output = io.StringIO()
        error = OSError(
            errno.ENOMEM, 'Cannot allocate memory', '/work/submission')

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_paths = [
                f'{temp_dir}/stdout',
                f'{temp_dir}/stderr',
            ]
            with mock.patch.object(
                    sandbox_runner.tempfile, 'mktemp', side_effect=temp_paths):
                with mock.patch.object(
                        sandbox_runner, 'parse_args', return_value=args):
                    with mock.patch.object(
                            sandbox_runner.subprocess, 'Popen', side_effect=error):
                        with mock.patch.object(
                                sandbox_runner.sys, 'stdout', output):
                            self.assertEqual(sandbox_runner.main(), 0)

        result = json.loads(output.getvalue())
        self.assertTrue(result['memory_limit_exceeded'])
        self.assertEqual(result['returncode'], 137)
        self.assertFalse(result['timed_out'])
        self.assertEqual(result['stdout_size'], 0)
        self.assertEqual(result['stderr_size'], 0)


if __name__ == '__main__':
    unittest.main()
