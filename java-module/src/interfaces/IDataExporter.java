package interfaces;
import java.util.List;
public interface IDataExporter {
    void exportData(List<String> rows, String path);
}
