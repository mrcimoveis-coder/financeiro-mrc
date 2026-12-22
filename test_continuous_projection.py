import unittest
from datetime import date
import pandas as pd
from finance_core import continuous_projection, normalize_launches


def launch(kind='Despesa', amount=1000, paid=0, status='Previsto', due='05/01/2027', competence='01/01/2027', nature='Operacional'):
    return {'Tipo de Operação': kind, 'Valor Previsto (R$)': amount,
            'Valor Realizado (R$)': paid, 'Status': status, 'Vencimento': due,
            'Competência': competence, 'Natureza': nature}


class ContinuousProjectionTests(unittest.TestCase):
    def project(self, records, end=date(2027,12,31), start=date(2026,12,17), bank=10000):
        return continuous_projection(normalize_launches(records), bank, start, end)

    def test_next_year_salary_change_affects_horizon(self):
        before = self.project([launch(amount=1000)])
        after = self.project([launch(amount=1500)])
        self.assertEqual(before.iloc[0].saldo_projetado, 10000)
        self.assertEqual(after.iloc[-1].saldo_projetado, before.iloc[-1].saldo_projetado - 500)

    def test_future_income_and_withdrawal_cross_year(self):
        result = self.project([launch(kind='Receita', amount=3000), launch(amount=2000, nature='Retirada de lucros')])
        january = result.iloc[1]
        self.assertEqual((january.receitas, january.despesas, january.retiradas, january.saldo_projetado), (3000,0,2000,11000))

    def test_prepaid_january_not_charged_twice(self):
        result = self.project([launch(amount=1000, paid=1000, status='Pago')], bank=9000)
        self.assertEqual(result.iloc[-1].saldo_projetado, 9000)

    def test_partial_payment_only_adds_outstanding(self):
        result = self.project([launch(amount=1000, paid=400, status='Parcial')], bank=9600)
        self.assertEqual(result.iloc[-1].saldo_projetado, 9000)
        self.assertEqual(result.despesas.sum(), 600)

    def test_receipt_partial_and_closed_different_amount(self):
        result = self.project([launch(kind='Receita', amount=1000, paid=400, status='Parcial'), launch(amount=1000, paid=800, status='Pago')])
        self.assertEqual(result.iloc[-1].saldo_projetado, 10600)

    def test_due_date_drives_cash_not_competence(self):
        result = self.project([launch(due='20/12/2026')], end=date(2026,12,31))
        self.assertEqual(result.iloc[0].despesas, 1000)

    def test_overdue_and_fallback_date(self):
        result = self.project([launch(due='10/11/2026'), launch(due='')])
        self.assertEqual(result.iloc[0].despesas, 1000)
        self.assertEqual(result.iloc[1].despesas, 1000)

    def test_future_outside_horizon_cancelled_and_empty(self):
        result = self.project([launch(), launch(status='Cancelado')], end=date(2026,12,31))
        self.assertEqual(result.iloc[-1].saldo_projetado, 10000)
        empty = self.project([])
        self.assertEqual(len(empty), 13)
        self.assertTrue(empty.saldo_projetado.eq(10000).all())

    def test_year_turn_preserves_projection_with_updated_bank(self):
        records = [launch(due='20/12/2026', competence='01/12/2026'), launch(amount=2000)]
        december = self.project(records)
        january = self.project([launch(amount=2000)], start=date(2027,1,1), bank=9000)
        self.assertEqual(december.iloc[-1].saldo_projetado, january.iloc[-1].saldo_projetado)


if __name__ == '__main__':
    unittest.main()

