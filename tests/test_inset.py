from app.pipeline.classify import mark_inset_stages


def test_sangria_y_revision_manual():
    def row(text, x=100, size=11, source="reglas"):
        return dict(page=1, text=text, x0=x, size=size, pw=400,
                    rel=.9 if x==100 else .42, source=source, label="texto")
    lines = [row("Un parlamento extenso.") for _ in range(4)]
    lines.extend([row("Con ansiedad.", 300, 9), row("¡Si fuera verdad!", 300),
                  row("Mientras dice esto, extien-", 310, 9),
                  row("de la mano.", 290, 9), row("Pausa.", 300, 9, "usuario"),
                  row("Mutis por la derecha.", 300, 9), row("Pausa.")])
    mark_inset_stages(lines)
    assert [i for i,l in enumerate(lines) if l["label"]=="acotacion"] == [4,6,7,9]

