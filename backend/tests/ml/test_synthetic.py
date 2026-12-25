from app.ml.synthetic import make_sales

def test_same_seed():
    sales_a = make_sales(50, 365, 42)
    sales_b = make_sales(50, 365, 42)

    assert sales_a.equals(sales_b)

def test_diff_seed():
    sales_a = make_sales(50, 365, 42)
    sales_b = make_sales(50, 365, 4)

    assert not sales_a.equals(sales_b)