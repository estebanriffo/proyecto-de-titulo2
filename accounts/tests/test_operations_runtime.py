"""Fallos de arranque: no confundir otros servicios ni dejar procesos vivos."""
import io
import socket
import subprocess
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from django.test import SimpleTestCase
from tools import serve_wsgi


class OperationsRuntimeTests(SimpleTestCase):
    def test_puerto_ocupado_se_rechaza_antes_de_crear_hijos(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1", 0)); occupied.listen()
            port = occupied.getsockname()[1]
            error = io.StringIO()
            with patch('sys.argv', ['serve_wsgi', '--workers', '1', '--port', str(port)]), \
                    patch.dict('sys.modules', {'waitress': Mock()}), \
                    patch.object(serve_wsgi.multiprocessing, 'get_context') as spawn, redirect_stderr(error):
                with self.assertRaises(SystemExit) as result:
                    serve_wsgi.main()
            self.assertEqual(result.exception.code, 2)
            self.assertIn(str(port), error.getvalue())
            spawn.assert_not_called()

    def context(self):
        context = Mock()
        receivers = [Mock(), Mock()]
        for receiver in receivers:
            receiver.poll.return_value = True
            receiver.recv.return_value = True
        processes = [Mock(), Mock()]
        for process in processes:
            process.is_alive.side_effect = [True, False]
        context.Pipe.side_effect = [(receiver, Mock()) for receiver in receivers]
        context.Process.side_effect = processes
        return context, receivers, processes

    def arguments(self):
        return ['serve_wsgi', '--workers', '2', '--port', '8027', '--backend-port', '8127',
            '--proxy', str(Path(__file__).resolve())]

    def test_hijo_que_falla_al_iniciar_no_deja_otro_hijo_activo(self):
        context, receivers, processes = self.context()
        receivers[1].recv.side_effect = EOFError
        with patch('sys.argv', self.arguments()), patch.dict('sys.modules', {'waitress': Mock()}), \
                patch.object(serve_wsgi.multiprocessing, 'get_context', return_value=context), \
                patch.object(serve_wsgi.socket, 'socket'), \
                patch.object(serve_wsgi.subprocess, 'Popen') as proxy:
            with self.assertRaisesRegex(RuntimeError, 'falló antes'):
                serve_wsgi.main()
        proxy.assert_not_called()
        for process in processes:
            process.terminate.assert_called_once()
            process.join.assert_called_once()
        for receiver in receivers: receiver.close.assert_called_once()

    def test_proxy_que_no_se_detiene_no_impide_retirar_los_hijos(self):
        context, receivers, processes = self.context()
        proxy = Mock()
        proxy.poll.side_effect = [None, 1, None]
        proxy.wait.side_effect = [subprocess.TimeoutExpired('proxy', 10), 0]
        with patch('sys.argv', self.arguments()), patch.dict('sys.modules', {'waitress': Mock()}), \
                patch.object(serve_wsgi.multiprocessing, 'get_context', return_value=context), \
                patch.object(serve_wsgi.socket, 'socket'), \
                patch.object(serve_wsgi.socket, 'create_connection', side_effect=OSError), \
                patch.object(serve_wsgi.subprocess, 'Popen', return_value=proxy), \
                patch.object(serve_wsgi.threading, 'Thread'), patch.object(serve_wsgi.time, 'sleep'), \
                redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'proxy local no completó'):
                serve_wsgi.main()
        proxy.terminate.assert_called_once()
        proxy.kill.assert_called_once()
        for process in processes:
            process.terminate.assert_called_once()
            process.join.assert_called_once()
