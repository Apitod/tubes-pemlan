package storage;
import interfaces.IDataExporter;
import java.io.FileWriter;
import java.io.IOException;
import java.util.List;
public class BookingStorage implements IDataExporter {
    public void exportData(List<String> rows, String path) {
        try (FileWriter writer = new FileWriter(path)) {
            writer.write("laporan\n");
            for (String row : rows) writer.write(row + "\n");
            System.out.println("Data diekspor ke: " + path);
        } catch (IOException e) {
            System.out.println("Gagal menyimpan: " + e.getMessage());
        }
    }
}
