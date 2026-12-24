package tax;
import interfaces.ITaxCalculator;
public class DomesticTax implements ITaxCalculator {
    public double calculateTax(double amount) { return amount * 0.05; }
    public String getName() { return "DomesticTax (5%)"; }
}
