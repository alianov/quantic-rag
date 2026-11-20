import os
import unittest

import psycopg

from quantic.config import database_parameters


@unittest.skipUnless(os.environ.get("QUANTIC_TEST_DATABASE") == "1", "Needs disposable provisioned PostgreSQL")
class PostgreSQLXmlTests(unittest.TestCase):
    def test_xml_queries_still_work_and_bad_entities_are_rejected(self):
        with psycopg.connect(**database_parameters(), autocommit=True) as connection:
            result = connection.execute("SELECT xpath('/policy/days/text()', xmlparse(DOCUMENT %s))::text[]", ("<policy><days>20</days></policy>",)).fetchone()
            self.assertEqual(result[0], ["20"])
            for xml in (
                '<!DOCTYPE x [<!ENTITY a "&a;">]><x>&a;</x>',
                '<!DOCTYPE x [<!ENTITY % a "&#37;a;">%a;]><x/>',
            ):
                with self.subTest(xml=xml), self.assertRaises(psycopg.errors.InvalidXmlDocument):
                    connection.execute("SELECT xmlparse(DOCUMENT %s)", (xml,))
            self.assertEqual(connection.execute("SELECT 1").fetchone(), (1,))
