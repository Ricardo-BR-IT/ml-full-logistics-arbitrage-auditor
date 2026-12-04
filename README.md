# ML-Full-Logistics-Arbitrage-Auditor (MERCADOLIVRE)

Automates the reconciliation of Mercado Envios Full storage fees, weight-based surcharges, and hidden 'long-term storage' penalties against actual sales revenue to prevent margin erosion.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadolivre/ml-full-logistics-arbitrage-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadolivre/ml-full-logistics-arbitrage-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadolivre/ml-full-logistics-arbitrage-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/ml-full-logistics-arbitrage-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
