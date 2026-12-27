# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import io
import json
import unittest

from app import app


class RecipeTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.headers = {'X-Local': '1'}
        self.raw = b'ID,Amount,City\n001,10,Pune\n002,,Pune\n003,20,\n'

    def process(self, raw=None, **opts):
        return self.client.post('/process', headers=self.headers, data={
            'file': (io.BytesIO(self.raw if raw is None else raw), 'data.csv'),
            **opts})

    def recipe(self):
        response = self.process(kind='recipe', trim='1', dedup='1', measure='1',
                                rules='{"1":{"method":"median"},"2":{"method":"mode"}}')
        self.assertEqual(response.status_code, 200)
        self.assertIn('cleaning-recipe.json', response.headers['Content-Disposition'])
        return json.loads(response.data)

    def test_round_trip(self):
        recipe = self.recipe()
        self.assertEqual(set(recipe), {'version', 'header', 'settings'})
        self.assertNotIn('Pune', json.dumps(recipe))
        response = self.process(recipe=json.dumps(recipe))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['cleaned'][1], ['002', '15', 'Pune'])
        self.assertEqual(response.json['cleaned'][2], ['003', '20', 'Pune'])
        self.assertEqual(response.json['settings'], recipe['settings'])

    def test_recompute_for_new_month(self):
        recipe = self.recipe()
        response = self.process(b'ID,Amount,City\n004,100,Mumbai\n005,,Mumbai\n006,200,\n',
                                recipe=json.dumps(recipe))
        self.assertEqual(response.json['cleaned'][1], ['005', '150', 'Mumbai'])

    def test_schema_order(self):
        response = self.process(b'Amount,ID,City\n10,001,Pune\n', recipe=json.dumps(self.recipe()))
        self.assertEqual(response.status_code, 400)
        self.assertIn('name and order', response.json['error'])

    def test_incompatible_numeric_type(self):
        response = self.process(b'ID,Amount,City\n001,oops,Pune\n', recipe=json.dumps(self.recipe()))
        self.assertEqual(response.status_code, 400)

    def test_bad_recipes(self):
        for raw in ['[1]', '{', 'null', 'x' * 66000]:
            with self.subTest(raw=raw[:20]):
                self.assertEqual(self.process(recipe=raw).status_code, 400)
        for key, value in [('version', 2), ('header', ['wrong']), ('settings', [])]:
            recipe = self.recipe()
            recipe[key] = value
            self.assertEqual(self.process(recipe=json.dumps(recipe)).status_code, 400)

    def test_unrecognized_settings(self):
        recipe = self.recipe()
        recipe['settings']['rules']['99'] = {'method': 'mode'}
        self.assertEqual(self.process(recipe=json.dumps(recipe)).status_code, 400)
        recipe = self.recipe()
        recipe['settings']['trim'] = 'false'
        self.assertEqual(self.process(recipe=json.dumps(recipe)).status_code, 400)

    def test_recipe_respects_local_guard(self):
        self.assertEqual(self.client.post('/process', data={'kind': 'recipe'}).status_code, 403)


if __name__ == '__main__':
    unittest.main()
