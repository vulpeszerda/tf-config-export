// DV-8390: 두 폴더의 같은 이름 PNG를 픽셀로 견줘, 다른 픽셀이 있는 가로 띠(위아래로 붙은 줄 묶음)를 찍는다.
// dvops_kt.py snap-same이 부른다(파이썬에 이미지 라이브러리가 없어 JDK ImageIO를 쓴다).
//   java SnapDiff.java <전 폴더> <후 폴더> <이름 목록 파일>
//   → 이름마다 한 줄: "<이름>\tSIZE\t<w>x<h>\t<w>x<h>" 또는 "<이름>\tBANDS\t<w>x<h>\t<y0>-<y1>:<x0>-<x1>,..." 또는 "<이름>\tERR\t<이유>"
import java.awt.image.BufferedImage;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import javax.imageio.ImageIO;

public class SnapDiff {
    static final int TOL = 16;  // 채널 차가 이보다 크면 다른 픽셀(안티에일리어싱 잡음은 넘기지 않는다)
    static final int GAP = 2;   // 이만큼 이하로 떨어진 다른 줄은 한 띠로 묶는다

    public static void main(String[] a) throws Exception {
        for (String name : Files.readAllLines(Path.of(a[2]))) {
            if (name.isBlank()) continue;
            try {
                BufferedImage p = ImageIO.read(new File(a[0], name)), q = ImageIO.read(new File(a[1], name));
                int w = p.getWidth(), h = p.getHeight();
                if (w != q.getWidth() || h != q.getHeight()) {
                    System.out.println(name + "\tSIZE\t" + w + "x" + h + "\t" + q.getWidth() + "x" + q.getHeight());
                    continue;
                }
                int[] rp = new int[w], rq = new int[w];
                List<int[]> bands = new ArrayList<>();
                int[] cur = null;
                for (int y = 0; y < h; y++) {
                    p.getRGB(0, y, w, 1, rp, 0, w);
                    q.getRGB(0, y, w, 1, rq, 0, w);
                    int x0 = -1, x1 = -1;
                    for (int x = 0; x < w; x++) {
                        int u = rp[x], v = rq[x];
                        if (u == v) continue;
                        int d = Math.max(Math.abs(((u >> 16) & 255) - ((v >> 16) & 255)),
                                Math.max(Math.abs(((u >> 8) & 255) - ((v >> 8) & 255)), Math.abs((u & 255) - (v & 255))));
                        if (d > TOL) { if (x0 < 0) x0 = x; x1 = x; }
                    }
                    if (x0 < 0) continue;
                    if (cur != null && y - cur[1] <= GAP + 1) {
                        cur[1] = y; cur[2] = Math.min(cur[2], x0); cur[3] = Math.max(cur[3], x1);
                    } else {
                        cur = new int[]{y, y, x0, x1};
                        bands.add(cur);
                    }
                }
                StringBuilder s = new StringBuilder(name + "\tBANDS\t" + w + "x" + h + "\t");
                for (int i = 0; i < bands.size(); i++) {
                    int[] b = bands.get(i);
                    s.append(i > 0 ? "," : "").append(b[0]).append('-').append(b[1]).append(':').append(b[2]).append('-').append(b[3]);
                }
                System.out.println(s);
            } catch (Exception e) {
                System.out.println(name + "\tERR\t" + e);
            }
        }
    }
}
