package tax;
import interfaces.ITaxCalculator;
public class PromoTax implements ITaxCalculator {
    public double calculateTax(double amount) { return amount * 0.01; }
    public String getName() { return "PromoTax (1% - implementasi baru OCP)"; }
}
