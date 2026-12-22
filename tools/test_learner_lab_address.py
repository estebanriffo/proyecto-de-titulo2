import unittest
from unittest.mock import patch

from deploy.learner_lab.address import caddy_configuration, public_address, update_environment, validate_address


class LearnerLabAddressTests(unittest.TestCase):
    ip = "13.222.96.203"
    dns = "ec2-13-222-96-203.compute-1.amazonaws.com"

    def test_real_public_ip_and_matching_ec2_dns(self):
        self.assertEqual(validate_address(self.ip, self.dns), (self.ip, self.dns))

    def test_private_loopback_and_ipv6_are_rejected(self):
        for ip in ("127.0.0.1", "172.31.15.19", "169.254.169.254", "::1"):
            with self.subTest(ip=ip), self.assertRaises(ValueError):
                validate_address(ip, self.dns)

    def test_other_dns_or_config_injection_is_rejected(self):
        for dns in ("example.com", "ec2-13-222-96-204.compute-1.amazonaws.com", self.dns + "\n}"):
            with self.subTest(dns=dns), self.assertRaises(ValueError):
                validate_address(self.ip, dns)

    def test_update_keeps_keys_providers_and_comments(self):
        original = "# comment\nSECRET_KEY=fake-test-secret\nSITE_URL=https://old.example\nALLOWED_HOSTS=old.example\nGEMINI_ENABLED=False\n"
        result = update_environment(original, self.ip, self.dns)
        self.assertIn("SECRET_KEY=fake-test-secret\n", result)
        self.assertIn("# comment\n", result)
        self.assertIn("GEMINI_ENABLED=False\n", result)
        self.assertIn("SITE_URL=https://" + self.ip + "\n", result)
        self.assertIn("ALLOWED_HOSTS=" + self.ip + "," + self.dns + "\n", result)
        self.assertNotIn("old.example", result)

    def test_update_adds_missing_values_and_is_idempotent(self):
        once = update_environment("DEBUG=False\n", self.ip, self.dns)
        self.assertEqual(update_environment(once, self.ip, self.dns), once)
        self.assertEqual(once.count("SITE_URL="), 1)

    def test_proxy_configuration_uses_public_ip_cert_and_authorized_backend(self):
        result = caddy_configuration(self.ip, self.dns)
        self.assertIn("https://" + self.ip + " {", result)
        # Los clientes que abren una IP pueden omitir SNI; deben recibir su certificado.
        self.assertIn("default_sni " + self.ip, result)
        self.assertIn("profile shortlived", result)
        self.assertIn("https://acme-v02.api.letsencrypt.org/directory", result)
        self.assertIn("reverse_proxy 127.0.0.1:8101 127.0.0.1:8102", result)
        self.assertNotIn("tls internal", result)
        self.assertNotIn("/var/lib/aprendo", result)
        self.assertNotIn("log {", result)

    def test_metadata_uses_token_and_does_not_query_iam_credentials(self):
        with patch("deploy.learner_lab.address.build_opener") as create:
            opener = create.return_value
            responses = [b"fake-token", self.ip.encode(), self.dns.encode()]
            opener.open.return_value.__enter__.return_value.read.side_effect = responses
            self.assertEqual(public_address(), (self.ip, self.dns))
            requests = [call.args[0] for call in opener.open.call_args_list]
            self.assertEqual(requests[0].method, "PUT")
            self.assertTrue(requests[0].full_url.endswith("/api/token"))
            self.assertTrue(requests[1].full_url.endswith("/meta-data/public-ipv4"))
            self.assertTrue(requests[2].full_url.endswith("/meta-data/public-hostname"))
            self.assertIn("fake-token", requests[1].headers.values())
            self.assertIn("fake-token", requests[2].headers.values())


if __name__ == "__main__":
    unittest.main()
