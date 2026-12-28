# Copyright 2026 Amit Kumar Singh
# SPDX-License-Identifier: Apache-2.0
import unittest
from custom_checks import validate_constraint, constraint_test
from recipes import validate_recipe

class ConstraintTests(unittest.TestCase):
    def test_inclusive_and_one_sided_range(self):
        rule={'type':'range','min':'0','max':'100'}
        validate_constraint(rule)
        passes=constraint_test(rule)
        for value in ('0','100','+1.25',' ','  2  '):
            self.assertTrue(passes(value))
        for value in ('-0.1','100.01','NaN','1e2','USD 5','1'*65):
            self.assertFalse(passes(value))
        self.assertTrue(constraint_test({'type':'range','min':'','max':'0'})('-2'))

    def test_precision_without_float(self):
        passes=constraint_test({'type':'range','min':'9007199254740993','max':''})
        self.assertFalse(passes('9007199254740992'))
        self.assertTrue(passes('9007199254740993'))

    def test_exact_list_and_blanks(self):
        rule={'type':'allowed','values':['Pending','Complete',' padded ']}
        validate_constraint(rule)
        passes=constraint_test(rule)
        for value in ('Pending','Complete',' padded ','  '):
            self.assertTrue(passes(value))
        for value in ('pending',' Pending','padded','Cancelled'):
            self.assertFalse(passes(value))

    def test_invalid_constraints(self):
        for rule in (None, [], {'type':'range','min':'','max':''},
                     {'type':'range','min':'2','max':'1'},
                     {'type':'range','min':1,'max':'2'},
                     {'type':'range','min':'NaN','max':''},
                     {'type':'allowed','values':['A','A']},
                     {'type':'allowed','values':[' ']},
                     {'type':'allowed','values':[[]]},
                     {'type':'allowed','values':['x'*101]},
                     {'type':'allowed','values':[str(i) for i in range(21)]},
                     {'type':'allowed','values':['A'],'extra':True}):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                validate_constraint(rule)

    def test_recipe_compatibility(self):
        rule={'type':'allowed','values':['A','B']}
        s=dict(trim=True,dedup=False,mode='keep',fill='Unknown',measure='',rules={'0':{'constraint':rule}})
        recipe=dict(version=1,header=['Status'],settings=s)
        self.assertEqual(validate_recipe(recipe,['Status'],[]),s)
        s['rules']={}
        self.assertEqual(validate_recipe(recipe,['Status'],[]),s)
