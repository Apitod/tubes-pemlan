package tax;
import interfaces.ITaxCalculator;
public class MemberTax implements ITaxCalculator {
    public double calculateTax(double amount) { return amount * 0.025; }
    public String getName() { return "MemberTax (2.5%)"; }
}
