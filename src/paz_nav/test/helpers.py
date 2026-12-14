from paz_nav.core.grid import Grid, GridSpec, OCCUPIED, UNKNOWN


def make_grid(width=10, height=10, resolution=1.0, origin=(0.0, 0.0), fill=0):
    return Grid(GridSpec(width, height, resolution, origin[0], origin[1]), fill=fill)


def with_walls(grid, cells):
    for col, row in cells:
        grid.set_value(col, row, OCCUPIED)
    return grid


def with_unknown(grid, cells):
    for col, row in cells:
        grid.set_value(col, row, UNKNOWN)
    return grid
